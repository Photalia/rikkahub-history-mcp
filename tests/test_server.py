from __future__ import annotations

import asyncio
from pathlib import Path

import pytest

from rikkahub_history_mcp import server


def test_text_parts_only_returns_user_or_assistant_text() -> None:
    assert server._text_parts(
        {
            "role": "USER",
            "parts": [
                {"type": "text", "text": " hello "},
                {"type": "reasoning", "text": "secret"},
                {"type": "text", "text": "world"},
            ],
        }
    ) == "hello\nworld"
    assert server._text_parts(
        {"role": "TOOL", "parts": [{"type": "text", "text": "do not expose"}]}
    ) == ""


def test_selected_message_honors_selected_branch() -> None:
    node = {
        "selectIndex": 1,
        "messages": [{"id": "old"}, {"id": "selected"}],
    }
    assert server._selected_message(node) == {"id": "selected"}
    assert server._selected_message({"selectIndex": 9, "messages": [{}]}) is None


def test_uuid_validation() -> None:
    value = "550e8400-e29b-41d4-a716-446655440000"
    assert server._validated_uuid(value, "id") == value
    with pytest.raises(ValueError, match="valid UUID"):
        server._validated_uuid("../settings", "id")


def test_http_token_is_required_and_must_be_strong() -> None:
    with pytest.raises(RuntimeError, match="required"):
        server._validated_http_token("")
    with pytest.raises(RuntimeError, match="at least"):
        server._validated_http_token("short")
    with pytest.raises(RuntimeError, match="Replace"):
        server._validated_http_token("change-me-to-a-long-random-token")
    token = "a" * server.MIN_HTTP_TOKEN_CHARS
    assert server._validated_http_token(token) == token


def test_explicit_url_validation() -> None:
    assert server.RikkaHubClient._normalize_base_url("http://192.168.0.2:8080/") == (
        "http://192.168.0.2:8080"
    )
    for invalid in (
        "ftp://192.168.0.2",
        "http://user:pass@192.168.0.2",
        "http://192.168.0.2/path",
        "http://192.168.0.2?token=x",
    ):
        with pytest.raises(ValueError):
            server.RikkaHubClient._normalize_base_url(invalid)


def test_last_ip_file_only_accepts_ip_literals(monkeypatch: pytest.MonkeyPatch, tmp_path: Path) -> None:
    state = tmp_path / "last-ip.txt"
    monkeypatch.setenv("RIKKAHUB_LAST_IP_FILE", str(state))
    client = server.RikkaHubClient()
    try:
        state.write_text("attacker.example", encoding="utf-8")
        assert client._read_last_ip() is None
        state.write_text("192.168.0.20", encoding="utf-8")
        assert client._read_last_ip() == "192.168.0.20"
    finally:
        client._http.close()


def test_http_client_does_not_inherit_proxy_environment(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setenv("HTTP_PROXY", "http://127.0.0.1:9")
    client = server.RikkaHubClient()
    try:
        assert client._http._trust_env is False
    finally:
        client._http.close()


def test_bearer_guard_rejects_missing_token() -> None:
    called = False
    sent: list[dict] = []

    async def app(scope, receive, send):
        nonlocal called
        called = True

    async def receive():
        return {"type": "http.request", "body": b"", "more_body": False}

    async def send(message):
        sent.append(message)

    guarded = server._bearer_guard(app, "x" * server.MIN_HTTP_TOKEN_CHARS)
    asyncio.run(guarded({"type": "http", "headers": []}, receive, send))

    assert called is False
    assert sent[0]["status"] == 401


def test_bearer_guard_accepts_matching_token() -> None:
    called = False
    token = "x" * server.MIN_HTTP_TOKEN_CHARS

    async def app(scope, receive, send):
        nonlocal called
        called = True

    async def receive():
        return {"type": "http.request", "body": b"", "more_body": False
        }

    async def send(message):
        raise AssertionError(f"guard unexpectedly sent {message!r}")

    guarded = server._bearer_guard(app, token)
    asyncio.run(
        guarded(
            {
                "type": "http",
                "headers": [(b"authorization", f"Bearer {token}".encode())],
            },
            receive,
            send,
        )
    )
    assert called is True


def test_search_limits_query_and_snippets(monkeypatch: pytest.MonkeyPatch) -> None:
    class FakeClient:
        def request(self, path, params=None):
            assert path == "/api/conversations/search"
            return [
                {
                    "conversationId": "conversation",
                    "nodeId": "node",
                    "messageId": "message",
                    "title": "t" * 2_000,
                    "snippet": "s" * 2_000,
                }
            ]

    monkeypatch.setattr(server, "client", FakeClient())
    result = server.search_conversations("needle", limit=1)
    assert len(result["items"][0]["title"]) == server.MAX_SNIPPET_CHARS
    assert len(result["items"][0]["snippet"]) == server.MAX_SNIPPET_CHARS
    assert result["security_notice"] == server.SECURITY_NOTICE

    with pytest.raises(ValueError, match="must not exceed"):
        server.search_conversations("x" * (server.MAX_QUERY_CHARS + 1))
