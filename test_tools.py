"""Live smoke test. Requires RIKKAHUB_WEB_PASSWORD and a reachable RikkaHub Web server."""
from rikkahub_history_mcp.server import (
    get_conversation_context,
    recent_conversations,
    search_conversations,
)

recent = recent_conversations(limit=2)
print("recent", len(recent["items"]), recent["has_more"])
assert recent["items"]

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
