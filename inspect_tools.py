
import json

from tools import build_tools


def main():

    tools = build_tools(
        customer_id="C-001"
    )

    print("=" * 60)
    print("RESOLVEAI TOOL REGISTRY")
    print("=" * 60)

    print(f"\nTotal available tools: {len(tools)}")

    for item in tools:

        print("\n" + "-" * 60)

        print("Tool name:")
        print(item.name)

        print("\nTool type:")
        print(type(item).__name__)

        print("\nTool description:")
        print(item.description)

        print("\nTool argument schema:")
        print(json.dumps(
            item.args_schema.model_json_schema(),
            indent=2
        ))


if __name__ == "__main__":
    main()
