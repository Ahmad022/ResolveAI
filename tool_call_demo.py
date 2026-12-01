
from pprint import pprint

from langchain_core.messages import (
    SystemMessage,
    HumanMessage
)

from llm import get_llm
from tools import build_tools


# Create the language model
model = get_llm()


# Create customer-specific tools
tools = build_tools(
    customer_id="C-001",
    include_writes=False
)


# Bind tools to the language model
model_with_tools = model.bind_tools(tools)


# Prepare conversation
messages = [
    SystemMessage(
        content=(
            "You are ResolveAI, a customer support assistant. "
            "Use available tools to retrieve actual business "
            "information. Never invent order details."
        )
    ),

    HumanMessage(
        content="What is the status of my order ORD-1001?"
    )
]


# Invoke the tool-enabled model
response = model_with_tools.invoke(messages)


print("=" * 60)
print("RESOLVEAI TOOL CALLING DEMONSTRATION")
print("=" * 60)

print("\nResponse type:")
print(type(response).__name__)

print("\nResponse content:")
print(response.content)

print("\nTool calls:")
pprint(response.tool_calls)

print("\nToken usage:")
pprint(response.usage_metadata)


# Create a registry for looking up tools by name
registry = {
    item.name: item
    for item in tools
}


# Store the original AIMessage
messages.append(response)


# Execute each requested tool
for tool_call in response.tool_calls:

    tool_name = tool_call["name"]

    print("\nExecuting tool:")
    print(tool_name)

    if tool_name not in registry:
        raise ValueError("Unknown tool requested.")

    selected_tool = registry[tool_name]

    tool_result = selected_tool.invoke(tool_call)

    print("\nTool result:")
    print(tool_result.content)

    print("\nTool response type:")
    print(type(tool_result).__name__)

    # Return observation to conversation
    messages.append(tool_result)


# Invoke the model again with tool observations
if response.tool_calls:

    final_response = model_with_tools.invoke(messages)

    print("\nNext model response:")
    print(final_response.content)

    print("\nAdditional tool calls:")
    pprint(final_response.tool_calls)
