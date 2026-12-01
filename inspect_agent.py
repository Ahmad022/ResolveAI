
from agent import build_agent


def main():

    agent = build_agent("C-001")

    print("=" * 60)
    print("RESOLVEAI AGENT ARCHITECTURE")
    print("=" * 60)

    print("\nAgent type:")
    print(type(agent))

    graph = agent.get_graph()

    print("\nGraph type:")
    print(type(graph))

    print("\nAvailable nodes:")

    for node_name in graph.nodes:
        print("-", node_name)

    print("\nGraph edges:")

    for edge in graph.edges:
        print(
            edge.source,
            "->",
            edge.target
        )

    print("\nMermaid graph representation:")
    print(graph.draw_mermaid())


if __name__ == "__main__":
    main()
