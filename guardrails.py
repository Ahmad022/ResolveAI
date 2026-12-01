
import json

from pydantic import ValidationError

from langchain.agents.middleware import (
    before_model,
    wrap_tool_call
)

from langchain_core.messages import (
    HumanMessage,
    AIMessage,
    ToolMessage
)


MAX_INPUT_CHARACTERS = 2000

MAX_MODEL_CALLS_PER_TURN = 8

MAX_HISTORY_MESSAGES = 100

MAX_HISTORY_CHARACTERS = 100_000


def validate_customer_input(text: str) -> str:

    if not isinstance(text, str):

        raise ValueError(
            "Customer input must be text."
        )

    text = text.strip()

    if not text:

        raise ValueError(
            "Customer input cannot be empty."
        )

    if len(text) > MAX_INPUT_CHARACTERS:

        raise ValueError(
            "Customer input exceeds the "
            "maximum permitted length."
        )

    return text


def count_current_turn_model_calls(messages):

    count = 0

    for message in reversed(messages):

        if isinstance(message, HumanMessage):
            break

        if isinstance(message, AIMessage):
            count += 1

    return count


def get_budget_violation(messages):

    if len(messages) >= MAX_HISTORY_MESSAGES:

        return (
            "Conversation history limit reached. "
            "Please start a new conversation."
        )

    history_characters = sum(

        len(str(message.content))

        + len(str(
            getattr(message, "tool_calls", [])
        ))

        for message in messages
    )

    if history_characters >= MAX_HISTORY_CHARACTERS:

        return (
            "Conversation context limit reached. "
            "Please start a new conversation."
        )

    model_calls = count_current_turn_model_calls(
        messages
    )

    if model_calls >= MAX_MODEL_CALLS_PER_TURN:

        return (
            "The investigation reached its execution "
            "limit. It may be incomplete. "
            "Any previously completed actions remain "
            "recorded in the business database."
        )

    return None


@before_model(can_jump_to=["end"])
def enforce_execution_budget(state, runtime):

    messages = state.get("messages", [])

    violation = get_budget_violation(
        messages
    )

    if violation:

        return {
            "messages": [
                AIMessage(
                    content=violation
                )
            ],

            "jump_to": "end"
        }

    return None


@wrap_tool_call
def handle_tool_validation_errors(
    request,
    handler
):

    try:

        return handler(request)

    except ValidationError:

        return ToolMessage(

            content=json.dumps({
                "ok": False,
                "error": (
                    "Invalid tool arguments. "
                    "Check the tool input schema."
                )
            }),

            name=request.tool_call["name"],

            tool_call_id=request.tool_call["id"],

            status="error"
        )
