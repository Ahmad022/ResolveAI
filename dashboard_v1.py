
import streamlit as st

from config import (
    APP_NAME,
    GROQ_MODEL
)

from database import (
    get_dashboard_metrics
)


# Page configuration
st.set_page_config(
    page_title=APP_NAME,
    page_icon="🤖",
    layout="wide"
)


# Application header
st.title("🤖 ResolveAI")

st.subheader(
    "Intelligent Customer Support "
    "and Business Process Automation"
)

st.divider()


# Retrieve live database statistics
metrics = get_dashboard_metrics()


# Dashboard metrics
col1, col2, col3 = st.columns(3)

with col1:

    st.metric(
        "Total Orders",
        metrics["total_orders"]
    )

with col2:

    st.metric(
        "Resolved Cases",
        metrics["resolved_cases"]
    )

with col3:

    st.metric(
        "Pending Cases",
        metrics["pending_cases"]
    )


st.divider()


# Application status
st.success(
    "Business database connected successfully."
)

st.info(
    "Agent intelligence will be integrated "
    "in upcoming development milestones."
)


# Sidebar
with st.sidebar:

    st.header("System Configuration")

    st.write("Application:", APP_NAME)

    st.write("Model:", GROQ_MODEL)

    st.write("Development Phase: 2")

    st.success("Frontend is running")

    st.success("Database is connected")
