
import json
import hashlib

from threading import RLock

from langchain_core.messages import (
    HumanMessage,
    AIMessage,
    ToolMessage
)

from agent_context import AgentContext

from guardrails import validate_customer_input

from database import initialize_database

from audit import record_event

from memory import make_thread_config

from hitl_agent import (
    open_hitl_agent,
    get_pending_review,
    resume_review
)


# =============================================
# 1. SERVICE LOCK
# =============================================

_SERVICE_LOCK = RLock()


# =============================================
# 2. GENERATE REVIEW IDENTIFIER
# =============================================

def make_review_id(
    thread_id,
    checkpoint_id,
    actions
):

    payload = {
        "thread_id": thread_id,
        "checkpoint_id": checkpoint_id,
        "actions": actions
    }

    encoded = json.dumps(
        payload,
        sort_keys=True,
        ensure_ascii=False
    ).encode("utf-8")

    return hashlib.sha256(
        encoded
    ).hexdigest()


# =============================================
# 3. VALIDATE HUMAN REVIEW DECISIONS
# =============================================

def validate_review_decisions(
    actions,
    decisions
):

    if not isinstance(decisions, list):

        raise ValueError(
            "Decisions must be a list."
        )

    if len(actions) != len(decisions):

        raise ValueError(
            "One decision is required "
            "for every proposed action."
        )

    validated = []

    for decision in decisions:

        if decision == {"type": "approve"}:

            validated.append({
                "type": "approve"
            })

        elif decision == {"type": "reject"}:

            validated.append({
                "type": "reject",

                "message": (
                    "The reviewer rejected "
                    "this action. Do not retry "
                    "during the current turn."
                )
            })

        else:

            raise ValueError(
                "Unsupported approval decision."
            )

    return validated


# =============================================
# 4. EXTRACT TOOL EXECUTION ACTIVITY
# =============================================

def extract_tool_activity(messages):

    requested_calls = {}

    activity = []

    for message in messages:

        if isinstance(message, AIMessage):

            for call in message.tool_calls:

                requested_calls[
                    call["id"]
                ] = call

        elif isinstance(message, ToolMessage):

            call = requested_calls.get(
                message.tool_call_id,
                {}
            )

            activity.append({

                "tool": (
                    message.name
                    or call.get("name")
                    or "unknown"
                ),

                "tool_call_id":
                    message.tool_call_id,

                "arguments":
                    call.get("args", {}),

                "result":
                    message.content,

                "status":
                    getattr(
                        message,
                        "status",
                        "unknown"
                    )
            })

    return activity


# =============================================
# 5. RETRIEVE INTERNAL SESSION STATE
# =============================================

def _session_state(agent, config):

    snapshot = agent.get_state(config)

    messages = snapshot.values.get(
        "messages",
        []
    )

    history = []

    for message in messages:

        if isinstance(message, HumanMessage):

            history.append({

                "role": "user",

                "content": message.content
            })

        elif (
            isinstance(message, AIMessage)
            and not message.tool_calls
            and not message.invalid_tool_calls
            and message.content
        ):

            history.append({

                "role": "assistant",

                "content": message.content
            })


    pending = get_pending_review(
        agent,
        config
    )

    review_id = None

    if pending is not None:

        thread_id = config[
            "configurable"
        ]["thread_id"]

        checkpoint_id = (
            snapshot.config
            .get("configurable", {})
            .get("checkpoint_id")
        )

        if not checkpoint_id:

            raise RuntimeError(
                "Missing checkpoint identifier."
            )

        review_id = make_review_id(
            thread_id,
            checkpoint_id,
            pending["action_requests"]
        )


    return {

        "history": history,

        "pending_review": pending,

        "review_id": review_id,

        "unfinished": bool(snapshot.next),

        "total_messages": len(messages),

        "total_tool_calls": sum(

            isinstance(message, ToolMessage)

            for message in messages
        ),

        "activity": extract_tool_activity(
            messages
        )
    }


# =============================================
# 6. CREATE THREAD CONFIGURATION
# =============================================

def _config(customer_id, session_id):

    return make_thread_config(

        customer_id,

        session_id,

        recursion_limit=60
    )


# =============================================
# 7. PUBLIC SESSION STATE INTERFACE
# =============================================

def get_session_state(
    customer_id,
    session_id
):

    config = _config(
        customer_id,
        session_id
    )

    with _SERVICE_LOCK:

        with open_hitl_agent(
            customer_id
        ) as agent:

            return _session_state(
                agent,
                config
            )


# =============================================
# 8. RECORD EXECUTION AUDIT EVENTS
# =============================================

def _record_execution_result(
    state,
    customer_id,
    thread_id
):

    record_event(

        "execution_returned",

        customer_id,

        thread_id,

        unfinished=state["unfinished"],

        total_tool_calls=state[
            "total_tool_calls"
        ]
    )


    if state["pending_review"]:

        record_event(

            "approval_required",

            customer_id,

            thread_id,

            review_id=state["review_id"],

            tools=[

                action["name"]

                for action in state[
                    "pending_review"
                ]["action_requests"]
            ]
        )


# =============================================
# 9. EXECUTE REQUEST WITH OPTIONAL STREAMING
# =============================================

def _execute_request(
    agent,
    config,
    text,
    on_update=None
):

    payload = {

        "messages": [

            HumanMessage(
                content=text
            )
        ]
    }

    context = AgentContext()


    # -----------------------------------------
    # Standard blocking execution
    # -----------------------------------------

    if on_update is None:

        return agent.invoke(

            payload,

            config=config,

            context=context
        )


    # -----------------------------------------
    # Streaming execution
    # -----------------------------------------

    for update in agent.stream(

        payload,

        config=config,

        context=context,

        stream_mode="updates"

    ):

        for node_name, data in update.items():

            if node_name == "__interrupt__":

                on_update(
                    "Human approval is required."
                )

                continue


            if not isinstance(data, dict):

                continue


            for message in data.get(
                "messages",
                []
            ):

                if isinstance(
                    message,
                    AIMessage
                ):

                    for call in message.tool_calls:

                        on_update(
                            "Tool requested: "
                            + call["name"]
                        )


                elif isinstance(
                    message,
                    ToolMessage
                ):

                    on_update(
                        "Tool response received: "
                        + str(message.name)
                    )


# =============================================
# 10. SUBMIT CUSTOMER REQUEST
# =============================================

def submit_request(
    customer_id,
    session_id,
    text,
    *,
    on_update=None
):

    # Validate customer input

    text = validate_customer_input(text)


    # Construct thread configuration

    config = _config(

        customer_id,

        session_id
    )

    thread_id = config[
        "configurable"
    ]["thread_id"]


    # Prevent concurrent service operations

    with _SERVICE_LOCK:

        initialize_database()

        with open_hitl_agent(
            customer_id
        ) as agent:


            # Retrieve current conversation state

            state = _session_state(
                agent,
                config
            )


            # Prevent new messages during approval

            if state["pending_review"]:

                raise RuntimeError(
                    "Resolve the pending approval "
                    "before sending a new request."
                )


            # Prevent unsafe continuation

            if state["unfinished"]:

                raise RuntimeError(
                    "This session has unfinished "
                    "execution. Inspect the state."
                )


            # Record incoming request

            record_event(

                "request_received",

                customer_id,

                thread_id,

                input_length=len(text)
            )


            # Execute agent with optional streaming

            try:

                _execute_request(

                    agent=agent,

                    config=config,

                    text=text,

                    on_update=on_update
                )

            except Exception as error:

                record_event(

                    "execution_failed",

                    customer_id,

                    thread_id,

                    error_type=type(error).__name__
                )

                raise


            # Retrieve updated persistent state

            state = _session_state(
                agent,
                config
            )


            # Record execution outcome

            _record_execution_result(

                state,

                customer_id,

                thread_id
            )


            return state


# =============================================
# 11. SUBMIT HUMAN REVIEW
# =============================================

def submit_review(
    customer_id,
    session_id,
    review_id,
    decisions
):

    # Construct conversation configuration

    config = _config(

        customer_id,

        session_id
    )

    thread_id = config[
        "configurable"
    ]["thread_id"]


    # Prevent concurrent review operations

    with _SERVICE_LOCK:

        with open_hitl_agent(
            customer_id
        ) as agent:


            # Retrieve current approval state

            state = _session_state(
                agent,
                config
            )

            pending = state["pending_review"]


            # Verify pending approval exists

            if pending is None:

                raise RuntimeError(
                    "No pending approval exists."
                )


            # Verify review identifier

            if review_id != state["review_id"]:

                raise ValueError(
                    "Stale or mismatched approval."
                )


            # Validate reviewer decisions

            validated = validate_review_decisions(

                pending["action_requests"],

                decisions
            )


            # Record reviewer activity

            record_event(

                "review_submitted",

                customer_id,

                thread_id,

                review_id=review_id,

                decision_types=[

                    decision["type"]

                    for decision in validated
                ]
            )


            # Resume interrupted execution

            try:

                resume_review(

                    agent,

                    config,

                    validated,

                    AgentContext()
                )

            except Exception as error:

                record_event(

                    "execution_failed",

                    customer_id,

                    thread_id,

                    error_type=type(error).__name__
                )

                raise


            # Retrieve updated session state

            state = _session_state(
                agent,
                config
            )


            # Record execution outcome

            _record_execution_result(

                state,

                customer_id,

                thread_id
            )


            return state
