# Changelog

## 2026-08-17

- 對公開 GitHub HEAD `2f4144a` 完成發布前安全審查，報告見 `SECURITY_AUDIT_20260817.md`。
- 確認公開 Git 歷史未發現真實密碼、JWT、Bearer token 或固定部署 IP，且 MCP 註冊工具維持唯讀。
- 發現三項宣傳前優先修復事項：`mcp>=1.20.0` 會解析到不相容的 MCP 2.0.0；HTTP 模式在 `0.0.0.0` 且 token 缺失時 fail-open；HTTPX 默認信任代理環境可能讓 LAN 憑證／資料經代理。
- 另確認 RikkaHub 上游全文搜尋不限目前 assistant，並記錄明文 HTTP、mDNS/候選主機信任、prompt injection 與輸入輸出界限等風險。
- 完成安全加固：依賴限制為 MCP 1.x；HTTP 模式強制高熵 Bearer 且安全預設改為 loopback；RikkaHub HTTP client 設 `trust_env=False`；JWT 綁定 base；驗證 URL／UUID／last-IP；限制 query、snippet、offset 與錯誤輸出。
- 保留 RikkaHub Web 無密碼相容模式，但 README 明確警告官方 Web API 在 JWT 關閉時的 LAN 暴露風險。
- 發布版本升至 `0.2.0`；新增 `SECURITY.md`、10 項 unit tests、Dependabot 與 Ruff/Bandit/pip-audit 開發配置；本地檢查全數通過。
- 已更新筆電實例並完成實機 smoke test：三個 tool 正常，未帶 MCP Bearer 的請求回傳 401，帶 Bearer 的 Streamable HTTP 端到端成功。
- 安全加固版已推送 GitHub `main`，遠端 commit `56a858e7a210322ce8169da8a994132b5fd0dc62`。

## 2026-08-15

- 修復 History MCP 對 RikkaHub Web Server 關閉 JWT/密碼時的不相容：`RIKKAHUB_WEB_PASSWORD` 留空時現在直接呼叫 API，不再嘗試 `/api/auth/token`。
- 將筆電上的 History MCP 實例切換為無密碼模式，透過 mDNS／區網位址連接手機，並重啟 Streamable HTTP 服務。
- 實機 smoke test 通過：`recent_conversations`、`search_conversations`、`get_conversation_context` 均回傳 200/OK。
- 同步更新 README 與 smoke test 說明，明確標示 Web 密碼為可選設定。

## 2026-08-01

- Initial read-only MCP bridge for the official RikkaHub Web API.
- Added recent conversation listing, full-text search, and bounded selected-branch context retrieval.
- Added mDNS discovery through `rikkahub.local`, JWT refresh, and last-known-IP fallback.
- Added Streamable HTTP Bearer protection and configurable DNS rebinding allowlists.
- Verified against RikkaHub Web API and an MCP Streamable HTTP client.
- 發布前完成去敏感化：真實 `start_http.ps1`、`start_hidden.vbs`、`.env`、state/log 均由 `.gitignore` 排除；新增 example 配置，Host/Origin allowlist 改為環境變數，測試 token 改由環境讀取。
- 建立 GitHub 私有倉庫 `Photalia/rikkahub-history-mcp` 並推送 main；首個 commit `feat: add read-only RikkaHub history MCP bridge`。公開提交內容掃描未包含 Web 密碼、部署 Bearer token、JWT 或筆電固定 IP。
- GitHub repo verified private, main commit `2f4144a885c94c3c990ac7d5e914d1e15ce7e39d`; local remote/upstream reset to token-free `https://github.com/Photalia/rikkahub-history-mcp.git` after push.
- 經使用者確認後將 GitHub 倉庫 visibility 由 private 改為 public；GitHub API 回報 `private=false`, `visibility=public`。
