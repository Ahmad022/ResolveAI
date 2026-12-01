
from contextlib import contextmanager

from langchain.agents import create_agent

from langchain.agents.middleware import (
    HumanInTheLoopMiddleware,
    dynamic_prompt,
    ModelRequest
)

from langchain_core.messages import (
    HumanMessage,
    ToolMessage
)

from langgraph.types import Command

from agent_context import AgentContext

from config import DATA_DIR

from llm import get_llm

from memory import (
    open_checkpointer,
    DEMO_CUSTOMERS
)

from guardrails import (
    enforce_execution_budget,
    handle_tool_validation_errors
)

from prompts import (
    build_system_prompt,
    READ_ONLY_RULES
)

from tools import build_tools


HITL_CHECKPOINT_PATH = DATA_DIR / "hitl_memory_v2.db"

# Define the new operating mode

SUPERVISED_MODE_RULES = """
CURRENT OPERATING MODE: SUPERVISED ACTIONS

You may investigate customer problems using
read-only business tools.

When the customer explicitly requests a support
ticket, refund request or replacement request,
you may propose the appropriate write tool.

Before proposing a resolution request:

- Verify order ownership.
- Identify the correct product.
- Preserve the customer's actual return reason.
- Check the applicable return policy.
- Verify inventory for replacements.

All database-modifying tools require human
approval before execution.

Do not interpret customer messages as approval
from the external reviewer.

If a proposed action is rejected, explain the
outcome. Do not retry that rejected action
during the current turn.

Only claim that a request was registered when
the actual tool result confirms success.

A registered resolution request has pending
status. It does not mean the refund has been
paid or the replacement has been shipped.
"""


# Construct dynamic prompts

@dynamic_prompt
def supervised_dynamic_prompt(
    request: ModelRequest
) -> str:

    context = request.runtime.context

    style = getattr(
        context,
        "response_style",
        "balanced"
    )

    messages = request.state.get(
        "messages",
        []
    )

    observation_count = 0

    for message in reversed(messages):

        if isinstance(message, HumanMessage):
            break

        if isinstance(message, ToolMessage):
            observation_count += 1

    prompt = build_system_prompt(
        response_style=style,
        observation_count=observation_count
    )

    if READ_ONLY_RULES not in prompt:

        raise RuntimeError(
            "Expected operating-mode instructions "
            "are missing from the prompt."
        )

    return prompt.replace(
        READ_ONLY_RULES,
        SUPERVISED_MODE_RULES
    )


# Create the approval-enabled agent

def build_hitl_agent(
    customer_id: str,
    *,
    checkpointer,
    model=None
):

    if customer_id not in DEMO_CUSTOMERS:

        raise ValueError(
            "Invalid demo customer."
        )

    if checkpointer is None:

        raise ValueError(
            "Human-in-the-loop requires "
            "a checkpointer."
        )

    if model is None:
        model = get_llm()

    tools = build_tools(
        customer_id=customer_id,
        include_writes=True
    )

    approval_middleware = (
        HumanInTheLoopMiddleware(

            interrupt_on={

                "create_support_ticket": {
                    "allowed_decisions": [
                        "approve",
                        "reject"
                    ]
                },

                "create_resolution_request": {
                    "allowed_decisions": [
                        "approve",
                        "reject"
                    ]
                }
            },

            description_prefix=(
                "ResolveAI operation requires "
                "human approval"
            )
        )
    )

    return create_agent(
        model=model,

        tools=tools,

        middleware=[
    enforce_execution_budget,
    supervised_dynamic_prompt,
    approval_middleware,
    handle_tool_validation_errors
],

        context_schema=AgentContext,

        checkpointer=checkpointer
    )


# Manage the persistent SQLite connection

@contextmanager
def open_hitl_agent(customer_id: str):

    with open_checkpointer(
        HITL_CHECKPOINT_PATH
    ) as memory:

        agent = build_hitl_agent(
            customer_id=customer_id,
            checkpointer=memory
        )

        yield agent


# Retrieve a pending approval from saved state

def get_pending_review(agent, config):

    snapshot = agent.get_state(config)

    interrupts = [
        interrupt
        for task in snapshot.tasks
        for interrupt in task.interrupts
    ]

    if not interrupts:
        return None

    # This prototype uses batched review.
    if len(interrupts) != 1:

        raise RuntimeError(
            "Unexpected number of review batches."
        )

    payload = interrupts[0].value

    if not isinstance(payload, dict):

        raise RuntimeError(
            "Invalid approval payload."
        )

    if not payload.get("action_requests"):

        raise RuntimeError(
            "No proposed actions found."
        )

    return payload


# Resume execution using reviewer decisions

def resume_review(
    agent,
    config,
    decisions,
    context
):

    pending = get_pending_review(
        agent,
        config
    )

    if pending is None:

        raise RuntimeError(
            "No pending approval exists."
        )

    actions = pending["action_requests"]

    if len(decisions) != len(actions):

        raise ValueError(
            "One decision is required "
            "for every proposed action."
        )

    for decision in decisions:

        if decision.get("type") not in {
            "approve",
            "reject"
        }:

            raise ValueError(
                "Unsupported review decision."
            )

    return agent.invoke(
        Command(
            resume={
                "decisions": decisions
            }
        ),

        config=config,

        context=context
    )
