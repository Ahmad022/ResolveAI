
from langchain_core.prompts import (
    PromptTemplate,
    ChatPromptTemplate
)


# Experiment 1: Text prompt template

template = PromptTemplate.from_template(
    """
You are {agent_name}, a professional customer
support assistant.

Your responsibility is to help customers with
{domain}.

Respond using a {tone} communication style.
"""
)

formatted_prompt = template.format(
    agent_name="ResolveAI",
    domain="order management",
    tone="professional"
)

print("=" * 50)
print("TEXT PROMPT TEMPLATE")
print("=" * 50)

print(formatted_prompt)


# Experiment 2: Chat prompt template

chat_template = ChatPromptTemplate.from_messages([
    (
        "system",
        "You are {agent_name}. "
        "Your operating mode is {mode}."
    ),
    (
        "human",
        "{customer_request}"
    )
])

prompt_value = chat_template.invoke({
    "agent_name": "ResolveAI",
    "mode": "read-only",
    "customer_request": "Track my order ORD-1001."
})

print("\nCHAT PROMPT VALUE")
print(type(prompt_value).__name__)

print("\nGENERATED MESSAGES")

for message in prompt_value.to_messages():

    print(type(message).__name__)
    print(message.content)
