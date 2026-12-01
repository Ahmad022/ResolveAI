
import logging

from time import perf_counter

from langchain.agents import create_agent

from langchain_core.messages import (
    AIMessage,
    HumanMessage,
    ToolMessage
)

from langgraph.errors import GraphRecursionError

from llm import get_llm
from tools import build_tools
from agent_context import (
    AgentContext,
    resolveai_dynamic_prompt
)


logger = logging.getLogger(__name__)




def build_agent(
    customer_id: str,
    *,
    checkpointer=None
):

    return create_agent(
        model=get_llm(),

        tools=build_tools(
            customer_id=customer_id,
            include_writes=False
        ),

        middleware=[
            resolveai_dynamic_prompt
        ],

        context_schema=AgentContext,

        checkpointer=checkpointer
    )




def run_agent(
    agent,
    user_input: str,
    recursion_limit: int = 20
):

    start_time = perf_counter()

    messages = []
    trace = []

    token_usage = {
        "input_tokens": 0,
        "output_tokens": 0,
        "total_tokens": 0
    }

    model_calls = 0
    completed = False

    answer = (
        "The agent could not complete "
        "the investigation."
    )

    try:

        result = agent.invoke(
            {
                "messages": [
                    HumanMessage(
                        content=user_input
                    )
                ]
            },
            config={
                "recursion_limit": recursion_limit
            }
        )

        messages = result["messages"]

        requested_calls = {}

        for message in messages:

            # Inspect model responses
            if isinstance(message, AIMessage):

                model_calls += 1

                usage = message.usage_metadata or {}

                for key in token_usage:

                    token_usage[key] += (
                        usage.get(key, 0)
                    )

                for call in message.tool_calls:

                    requested_calls[call["id"]] = call

            # Inspect tool execution results
            elif isinstance(message, ToolMessage):

                call = requested_calls.get(
                    message.tool_call_id,
                    {}
                )

                trace.append({
                    "tool": message.name,

                    "tool_call_id":
                        message.tool_call_id,

                    "arguments":
                        call.get("args", {}),

                    "result": message.content,

                    "status":
                        getattr(
                            message,
                            "status",
                            "unknown"
                        )
                })

        # Extract final model response
        if messages:

            last_message = messages[-1]

            if (
                isinstance(last_message, AIMessage)
                and not last_message.tool_calls
                and not last_message.invalid_tool_calls
                and last_message.content
            ):

                answer = last_message.content
                completed = True

    except GraphRecursionError:

        answer = (
            "The agent reached its execution limit "
            "before completing the investigation."
        )

    except Exception:

        logger.exception("Agent execution failed")

        answer = (
            "The agent encountered an execution error. "
            "Please try again."
        )

    return {
        "completed": completed,

        "answer": answer,

        "messages": messages,

        "trace": trace,

        "model_calls": model_calls,

        "token_usage": token_usage,

        "latency_seconds": round(
            perf_counter() - start_time,
            3
        )
    }
