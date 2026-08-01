"""Read-only MCP bridge for RikkaHub's official Web API."""
from __future__ import annotations

import hmac
import json
import logging
import os
import socket
import time
from dataclasses import dataclass
from typing import Any

import httpx
from mcp.server.fastmcp import FastMCP
from mcp.server.transport_security import TransportSecuritySettings

logger = logging.getLogger("rikkahub-history-mcp")
logging.basicConfig(level=logging.INFO)

DEFAULT_HOSTS = ("rikkahub.local",)
DEFAULT_PORT = 8080
MAX_RESULT_CHARS = 24_000
MAX_WINDOW_SIDE = 20

mcp = FastMCP(
    "rikkahub-history-mcp",
    transport_security=TransportSecuritySettings(
        enable_dns_rebinding_protection=True,
        allowed_hosts=list(
            dict.fromkeys(
                ["127.0.0.1:8766", "localhost:8766"]
                + [
                    value.strip()
                    for value in os.getenv("RIKKAHUB_HISTORY_ALLOWED_HOSTS", "").split(",")
                    if value.strip()
                ]
            )
        ),
        allowed_origins=list(
            dict.fromkeys(
                ["http://127.0.0.1:8766", "http://localhost:8766"]
                + [
                    value.strip()
                    for value in os.getenv("RIKKAHUB_HISTORY_ALLOWED_ORIGINS", "").split(",")
                    if value.strip()
                ]
            )
        ),
    ),
)


class RikkaHubUnavailable(RuntimeError):
    pass


@dataclass
class Token:
    value: str
    expires_at_ms: int


class RikkaHubClient:
    def __init__(self) -> None:
        self.port = int(os.getenv("RIKKAHUB_WEB_PORT", str(DEFAULT_PORT)))
        self.password = os.getenv("RIKKAHUB_WEB_PASSWORD", "")
        self.explicit_url = os.getenv("RIKKAHUB_WEB_URL", "").rstrip("/")
        self.last_ip_file = os.getenv("RIKKAHUB_LAST_IP_FILE", "").strip()
        self.timeout = httpx.Timeout(15.0, connect=4.0)
        self._token: Token | None = None
        self._working_base: str | None = None

    def _candidate_hosts(self) -> list[str]:
        result: list[str] = []
        if self.explicit_url:
            result.append(self.explicit_url)
        for host in DEFAULT_HOSTS:
            result.append(f"http://{host}:{self.port}")
        if self.last_ip_file:
            try:
                ip = open(self.last_ip_file, encoding="utf-8").read().strip()
                if ip:
                    result.append(f"http://{ip}:{self.port}")
            except OSError:
                pass
        # DNS/mDNS can briefly lag after Wi-Fi reconnect. Resolve again on each request.
        for host in DEFAULT_HOSTS:
            try:
                for info in socket.getaddrinfo(host, self.port, socket.AF_INET, socket.SOCK_STREAM):
                    result.append(f"http://{info[4][0]}:{self.port}")
            except OSError:
                pass
        if self._working_base:
            result.insert(0, self._working_base)
        return list(dict.fromkeys(result))

    def _save_last_ip(self, base: str) -> None:
        if not self.last_ip_file:
            return
        host = httpx.URL(base).host
        try:
            socket.inet_aton(host)
        except OSError:
            return
        try:
            os.makedirs(os.path.dirname(self.last_ip_file), exist_ok=True)
            with open(self.last_ip_file, "w", encoding="utf-8") as f:
                f.write(host)
        except OSError:
            logger.warning("Unable to persist last RikkaHub IP", exc_info=True)

    def _login(self, base: str) -> Token:
        if not self.password:
            raise RikkaHubUnavailable("RIKKAHUB_WEB_PASSWORD is not configured")
        response = httpx.post(
            f"{base}/api/auth/token",
            json={"password": self.password},
            timeout=self.timeout,
        )
        response.raise_for_status()
        body = response.json()
        return Token(body["token"], int(body["expiresAt"]))

    def request(self, path: str, params: dict[str, Any] | None = None) -> Any:
        failures: list[str] = []
        for base in self._candidate_hosts():
            try:
                if self._token is None or self._token.expires_at_ms < int(time.time() * 1000) + 60_000:
                    self._token = self._login(base)
                response = httpx.get(
                    f"{base}{path}",
                    params=params,
                    headers={"Authorization": f"Bearer {self._token.value}"},
                    timeout=self.timeout,
                )
                if response.status_code == 401:
                    self._token = self._login(base)
                    response = httpx.get(
                        f"{base}{path}",
                        params=params,
                        headers={"Authorization": f"Bearer {self._token.value}"},
                        timeout=self.timeout,
                    )
                response.raise_for_status()
                self._working_base = base
                self._save_last_ip(base)
                return response.json()
            except (httpx.HTTPError, OSError, KeyError, ValueError) as exc:
                failures.append(f"{base}: {type(exc).__name__}: {exc}")
                self._token = None
        raise RikkaHubUnavailable(
            "RikkaHub Web API is unreachable. Ensure Web Server is enabled and the phone is on the same Wi-Fi. "
            + " | ".join(failures[-3:])
        )


client = RikkaHubClient()


def _selected_message(node: dict[str, Any]) -> dict[str, Any] | None:
    alternatives = node.get("messages") or []
    index = node.get("selectIndex", 0)
    if not isinstance(index, int) or not 0 <= index < len(alternatives):
        return None
    return alternatives[index]


def _text_parts(message: dict[str, Any]) -> str:
    role = str(message.get("role", "")).upper()
    if role not in {"USER", "ASSISTANT"}:
        return ""
    texts: list[str] = []
    for part in message.get("parts") or []:
        if isinstance(part, dict) and part.get("type") == "text":
            text = part.get("text")
            if isinstance(text, str) and text.strip():
                texts.append(text.strip())
    return "\n".join(texts)


@mcp.tool()
def recent_conversations(limit: int = 10, offset: int = 0) -> dict[str, Any]:
    """列出 RikkaHub 當前助手的最近對話（唯讀）。

    僅回傳 ID、標題與時間，不載入完整訊息。limit 預設 10，最大 50。
    """
    limit = max(1, min(limit, 50))
    offset = max(0, offset)
    page = client.request("/api/conversations/paged", {"offset": offset, "limit": limit})
    return {
        "items": [
            {
                "conversation_id": item.get("id"),
                "assistant_id": item.get("assistantId"),
                "title": item.get("title") or "Untitled",
                "updated_at_ms": item.get("updateAt"),
                "created_at_ms": item.get("createAt"),
                "is_pinned": bool(item.get("isPinned")),
            }
            for item in page.get("items", [])
        ],
        "next_offset": page.get("nextOffset"),
        "has_more": bool(page.get("hasMore")),
    }


@mcp.tool()
def search_conversations(query: str, limit: int = 15) -> dict[str, Any]:
    """全文搜尋 RikkaHub 歷史對話（唯讀）。

    使用精簡關鍵詞搜尋。回傳 conversation_id、node_id、message_id 與短片段；
    需要前後文時再呼叫 get_conversation_context。limit 預設 15，最大 50。
    """
    query = query.strip()
    if not query:
        raise ValueError("query must not be blank")
    limit = max(1, min(limit, 50))
    results = client.request("/api/conversations/search", {"query": query})
    return {
        "query": query,
        "items": [
            {
                "conversation_id": item.get("conversationId"),
                "node_id": item.get("nodeId"),
                "message_id": item.get("messageId"),
                "title": item.get("title") or "Untitled",
                "updated_at_ms": item.get("updateAt"),
                "snippet": item.get("snippet", ""),
            }
            for item in results[:limit]
        ],
    }


@mcp.tool()
def get_conversation_context(
    conversation_id: str,
    node_id: str,
    before: int = 4,
    after: int = 6,
) -> dict[str, Any]:
    """讀取搜尋命中點附近的 selected-branch 對話文字（唯讀）。

    conversation_id 和 node_id 取自 search_conversations。只輸出目前選中的 USER/ASSISTANT
    文字，排除 reasoning、工具呼叫、工具結果與附件。before/after 各最大 20。
    """
    before = max(0, min(before, MAX_WINDOW_SIDE))
    after = max(0, min(after, MAX_WINDOW_SIDE))
    conversation = client.request(f"/api/conversations/{conversation_id}")
    nodes = conversation.get("messages") or []
    anchor = next((i for i, node in enumerate(nodes) if node.get("id") == node_id), -1)
    if anchor < 0:
        raise ValueError("node_id does not exist in the conversation")
    start = max(0, anchor - before)
    end = min(len(nodes), anchor + after + 1)
    output: list[dict[str, Any]] = []
    remaining = MAX_RESULT_CHARS
    for node in nodes[start:end]:
        message = _selected_message(node)
        if not message:
            continue
        text = _text_parts(message)
        if not text:
            continue
        text = text[:remaining]
        output.append(
            {
                "node_id": node.get("id"),
                "message_id": message.get("id"),
                "role": str(message.get("role", "")).lower(),
                "text": text,
                "is_anchor": node.get("id") == node_id,
            }
        )
        remaining -= len(text)
        if remaining <= 0:
            break
    return {
        "conversation_id": conversation.get("id"),
        "assistant_id": conversation.get("assistantId"),
        "title": conversation.get("title") or "Untitled",
        "anchor_node_id": node_id,
        "messages": output,
        "truncated": remaining <= 0,
    }


def _bearer_guard(app: Any, expected: str | None) -> Any:
    async def guarded(scope: dict, receive: Any, send: Any) -> None:
        if expected is None or scope.get("type") != "http":
            await app(scope, receive, send)
            return
        headers = {k.decode().lower(): v.decode() for k, v in scope.get("headers", [])}
        presented = headers.get("authorization", "")
        token = presented[7:].strip() if presented.lower().startswith("bearer ") else ""
        if not hmac.compare_digest(token, expected):
            await send({"type": "http.response.start", "status": 401, "headers": [(b"content-type", b"text/plain"), (b"www-authenticate", b"Bearer")]})
            await send({"type": "http.response.body", "body": b"unauthorized"})
            return
        await app(scope, receive, send)
    return guarded


def main() -> None:
    mode = os.getenv("RIKKAHUB_HISTORY_RUN_MODE", "stdio").strip().lower()
    if mode == "stdio":
        mcp.run(transport="stdio")
        return
    host = os.getenv("RIKKAHUB_HISTORY_HOST", "0.0.0.0")
    port = int(os.getenv("RIKKAHUB_HISTORY_PORT", "8766"))
    token = os.getenv("RIKKAHUB_HISTORY_TOKEN", "").strip() or None
    app = _bearer_guard(mcp.streamable_http_app(), token)
    import uvicorn
    uvicorn.run(app, host=host, port=port, log_level="info")


if __name__ == "__main__":
    main()
