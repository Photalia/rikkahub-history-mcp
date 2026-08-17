"""Live smoke test against a reachable RikkaHub Web server.

Set RIKKAHUB_WEB_PASSWORD when RikkaHub Web JWT is enabled. Leave it empty
only when the official Web server is intentionally running without JWT.
"""
from rikkahub_history_mcp.server import (
    get_conversation_context,
    recent_conversations,
    search_conversations,
)


def main() -> None:
    recent = recent_conversations(limit=2)
    print("recent", len(recent["items"]), recent["has_more"])
    if not recent["items"]:
        raise RuntimeError("No recent conversations were returned")

    searched = search_conversations("test", limit=2)
    print("search", len(searched["items"]))
    if searched["items"]:
        hit = searched["items"][0]
        context = get_conversation_context(
            hit["conversation_id"],
            hit["node_id"],
            before=1,
            after=1,
        )
        print("context", len(context["messages"]))
    print("OK")


if __name__ == "__main__":
    main()
