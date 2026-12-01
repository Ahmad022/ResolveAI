
from dataclasses import dataclass

from typing import Literal

from langchain.agents.middleware import (
    dynamic_prompt,
    ModelRequest
)

from langchain_core.messages import (
    HumanMessage,
    ToolMessage
)

from prompts import build_system_prompt


@dataclass(frozen=True)
class AgentContext:

    response_style: Literal[
        "concise",
        "balanced",
        "detailed"
    ] = "balanced"


@dynamic_prompt
def resolveai_dynamic_prompt(
    request: ModelRequest
) -> str:

    # Retrieve application runtime configuration
    context = request.runtime.context

    response_style = getattr(
        context,
        "response_style",
        "balanced"
    )


    # Retrieve current execution state
    messages = request.state.get(
        "messages",
        []
    )


    # Count observations for the latest user turn
    observation_count = 0

    for message in reversed(messages):

        if isinstance(message, HumanMessage):
            break

        if isinstance(message, ToolMessage):
            observation_count += 1


    # Construct instructions for this model call
    return build_system_prompt(
        response_style=response_style,
        observation_count=observation_count
    )
