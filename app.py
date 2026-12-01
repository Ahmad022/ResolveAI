
import logging

from uuid import uuid4

import streamlit as st

from config import (
    APP_NAME,
    GROQ_MODEL
)

from database import initialize_database

from dashboard_data import get_customer_workspace

from memory import make_thread_config

from guardrails import MAX_INPUT_CHARACTERS

from agent_service import (
    get_session_state,
    submit_request,
    submit_review
)


logger = logging.getLogger(__name__)


# =============================================
# 1. APPLICATION CONFIGURATION
# =============================================

st.set_page_config(
    page_title="ResolveAI",
    page_icon="🤖",
    layout="wide",
    initial_sidebar_state="expanded"
)


CUSTOMERS = {
    "C-001": "Ali Demo",
    "C-002": "Sara Demo",
    "C-003": "Ahmed Demo"
}


# =============================================
# 2. UTILITY FUNCTIONS
# =============================================

def new_session():

    st.session_state.session_name = (
        "chat-" + uuid4().hex[:10]
    )


def show_error(error):

    logger.error(
        "ResolveAI operation failed: %s",
        type(error).__name__
    )

    st.error(
        "The operation could not be completed. "
        "Refresh the session and inspect the "
        "saved state before attempting it again."
    )


def render_records(records, empty_message):

    if records:

        st.dataframe(
            records,
            use_container_width=True,
            hide_index=True
        )

    else:

        st.info(empty_message)


# =============================================
# 3. INITIALISE APPLICATION
# =============================================

try:

    initialize_database()

except Exception as error:

    show_error(error)

    st.stop()


if "session_name" not in st.session_state:

    st.session_state.session_name = "main"


# =============================================
# 4. SIDEBAR WORKSPACE
# =============================================

with st.sidebar:

    st.title("🤖 ResolveAI")

    st.caption(
        "Agentic Customer Support Platform"
    )

    st.divider()

    st.subheader("Customer workspace")

    customer_id = st.selectbox(

        "Demo customer",

        options=list(CUSTOMERS.keys()),

        format_func=lambda value: (
            f"{CUSTOMERS[value]} · {value}"
        )
    )

    session_id = st.text_input(

        "Conversation session",

        key="session_name",

        help=(
            "Enter an existing session name "
            "to restore its conversation."
        )
    ).strip()

    st.button(

        "＋ New conversation",

        on_click=new_session,

        use_container_width=True
    )

    st.button(
        "Refresh workspace",
        use_container_width=True
    )

    st.divider()

    st.subheader("Agent configuration")

    st.caption("Language model")

    st.code(
        GROQ_MODEL,
        language=None
    )

    st.success("Persistent memory enabled")

    st.success("Human approval enabled")

    st.success("Execution guardrails enabled")

    st.divider()

    st.warning(
        "Teaching environment. Customer identities "
        "and reviewer permissions are simulated. "
        "Use fictional data only."
    )

    st.caption("ResolveAI · Milestone 11")


# =============================================
# 5. LOAD CUSTOMER AND AGENT STATE
# =============================================

try:

    make_thread_config(
        customer_id,
        session_id
    )

except ValueError as error:

    st.warning(str(error))

    st.stop()


try:

    workspace = get_customer_workspace(
        customer_id
    )

    state = get_session_state(
        customer_id,
        session_id
    )

except Exception as error:

    show_error(error)

    st.stop()


metrics = workspace["metrics"]

pending = state["pending_review"]


# =============================================
# 6. MAIN DASHBOARD
# =============================================

st.title("ResolveAI")

st.caption(
    "Intelligent Customer Support "
    "and Business Process Automation"
)

st.write(
    f"Customer workspace: "
    f"**{workspace['customer']['name']}**"
)

st.caption(
    f"Conversation: {session_id}"
)


col1, col2, col3, col4 = st.columns(4)

col1.metric(
    "Total orders",
    metrics["total_orders"]
)

col2.metric(
    "Open support tickets",
    metrics["open_tickets"]
)

col3.metric(
    "Resolved tickets",
    metrics["resolved_tickets"]
)

col4.metric(
    "Pending resolutions",
    metrics["pending_resolutions"]
)

st.divider()


# =============================================
# 7. APPLICATION NAVIGATION
# =============================================

chat_tab, orders_tab, support_tab, activity_tab = (
    st.tabs([
        "💬 Agent Chat",
        "📦 My Orders",
        "🎫 Support Centre",
        "⚙️ Agent Activity"
    ])
)


# =============================================
# 8. AGENT CHAT
# =============================================

with chat_tab:

    st.subheader("Customer Support Assistant")

    if not state["history"]:

        with st.chat_message("assistant"):

            st.write(
                f"Hello! Welcome to ResolveAI. "
                f"How can I help you today?"
            )

        st.caption(
            "You can ask about orders, deliveries, "
            "refunds, replacement eligibility "
            "or support tickets."
        )


    # Render persisted conversation history

    for message in state["history"]:

        with st.chat_message(message["role"]):

            st.write(message["content"])


    # =========================================
    # 9. HUMAN APPROVAL INTERFACE
    # =========================================

    if pending:

        st.warning(
            "The agent is waiting for "
            "human approval."
        )

        actions = pending["action_requests"]

        review_id = state["review_id"]

        with st.container(border=True):

            st.subheader(
                "🛡️ Supervisor Review"
            )

            st.caption(
                "Review every proposed operation "
                "before submitting a decision."
            )

            with st.form(
                key=f"review_{review_id}"
            ):

                choices = []

                for index, action in enumerate(
                    actions
                ):

                    st.markdown(
                        f"**Action {index + 1}**"
                    )

                    st.code(
                        action["name"],
                        language=None
                    )

                    st.json(action["args"])

                    description = action.get(
                        "description",
                        ""
                    )

                    if description:

                        st.text(description)

                    choice = st.radio(

                        "Reviewer decision",

                        options=[
                            "Select decision",
                            "Approve",
                            "Reject"
                        ],

                        horizontal=True,

                        key=(
                            f"decision_"
                            f"{review_id}_{index}"
                        )
                    )

                    choices.append(choice)

                    st.divider()


                review_submitted = (
                    st.form_submit_button(
                        "Submit review",
                        type="primary",
                        use_container_width=True
                    )
                )


            if review_submitted:

                if "Select decision" in choices:

                    st.error(
                        "Select a decision "
                        "for every action."
                    )

                else:

                    decisions = [

                        {
                            "type": (
                                "approve"
                                if choice == "Approve"
                                else "reject"
                            )
                        }

                        for choice in choices
                    ]

                    try:

                        with st.spinner(
                            "Resuming approved "
                            "agent execution..."
                        ):

                            submit_review(

                                customer_id,

                                session_id,

                                review_id,

                                decisions
                            )

                    except Exception as error:

                        show_error(error)

                        st.stop()

                    st.rerun()


    elif state["unfinished"]:

        st.error(
            "This conversation contains unfinished "
            "execution. Inspect its checkpoint "
            "or start a new conversation."
        )


    # =========================================
    # 10. CUSTOMER INPUT
    # =========================================

    prompt = st.chat_input(

        "Ask ResolveAI about your order...",

        max_chars=MAX_INPUT_CHARACTERS,

        disabled=(
            pending is not None
            or state["unfinished"]
        ),

        key=f"chat_{customer_id}_{session_id}"
    )


    if prompt:

        with st.chat_message("user"):

            st.write(prompt)

        try:

            with st.status(

                "ResolveAI is investigating...",

                expanded=True

            ) as progress:

                def display_progress(message):

                    st.write(message)

                new_state = submit_request(

                    customer_id,

                    session_id,

                    prompt,

                    on_update=display_progress
                )

                if new_state["pending_review"]:

                    progress.update(

                        label=(
                            "Waiting for "
                            "human approval"
                        ),

                        state="complete"
                    )

                elif new_state["unfinished"]:

                    progress.update(

                        label=(
                            "Execution remains "
                            "unfinished"
                        ),

                        state="error"
                    )

                else:

                    progress.update(

                        label="Agent execution returned",

                        state="complete"
                    )

        except Exception as error:

            show_error(error)

            st.stop()


        # Reload authoritative persistent state

        st.rerun()


# =============================================
# 11. CUSTOMER ORDERS
# =============================================

with orders_tab:

    st.subheader("Order history")

    render_records(
        workspace["orders"],
        "No orders are available."
    )

    st.divider()

    st.subheader("Purchased products")

    render_records(
        workspace["items"],
        "No purchased products are available."
    )


# =============================================
# 12. SUPPORT CENTRE
# =============================================

with support_tab:

    st.subheader("Support tickets")

    render_records(

        workspace["tickets"],

        "No support tickets have been created."
    )

    st.divider()

    st.subheader(
        "Refund and replacement requests"
    )

    st.caption(
        "A pending request is not a completed "
        "refund or replacement shipment."
    )

    render_records(

        workspace["resolutions"],

        "No resolution requests have been created."
    )


# =============================================
# 13. AGENT ACTIVITY
# =============================================

with activity_tab:

    st.subheader("Agent execution activity")

    activity = state["activity"]

    m1, m2, m3 = st.columns(3)

    m1.metric(
        "Stored messages",
        state["total_messages"]
    )

    m2.metric(
        "Tool observations",
        state["total_tool_calls"]
    )

    m3.metric(
        "Pending review",
        "Yes" if pending else "No"
    )

    st.divider()

    if not activity:

        st.info(
            "No tool execution activity "
            "has been recorded in this session."
        )

    else:

        st.caption(
            "Displaying the latest 30 "
            "tool observations."
        )

        for index, event in enumerate(

            reversed(activity[-30:]),

            start=1

        ):

            with st.expander(

                f"{index}. {event['tool']}"
            ):

                st.caption(
                    f"Tool call ID: "
                    f"{event['tool_call_id']}"
                )

                st.markdown("**Arguments**")

                st.json(event["arguments"])

                st.markdown("**Observation**")

                st.code(
                    str(event["result"]),
                    language=None
                )

                st.caption(
                    f"Message status: "
                    f"{event['status']}"
                )

    if pending:

        st.warning(
            "The agent has proposed an action "
            "that requires reviewer approval."
        )


# =============================================
# 14. APPLICATION FOOTER
# =============================================

st.divider()

st.caption(
    f"{APP_NAME} | LangChain · LangGraph · "
    "Groq · SQLite · Streamlit"
)
