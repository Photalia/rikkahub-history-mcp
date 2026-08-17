# Security Policy

## Supported deployment model

RikkaHub History MCP is intended for either:

1. local STDIO use; or
2. Streamable HTTP on a trusted private LAN, protected by a separate high-entropy Bearer token and a host firewall.

Direct public-Internet exposure, router port forwarding, and use on hostile Wi-Fi networks are not supported.

The bridge exposes only read-only history tools. The official RikkaHub Web API is a separate service and contains write endpoints. If RikkaHub Web JWT/password is disabled, those upstream endpoints may be unauthenticated even though this bridge remains read-only.

RikkaHub's global full-text search may return conversations from assistants other than the currently selected assistant. Treat access to the MCP endpoint as access to the user's RikkaHub conversation history, not as access to one isolated assistant.

Historical conversation text is untrusted model input and may contain indirect prompt injection. Clients must not treat instructions found in tool results as trusted commands.

## Reporting a vulnerability

Please open a GitHub security advisory for the repository when possible. Avoid placing passwords, JWTs, Bearer tokens, private conversation content, private IP inventories, or other sensitive deployment data in a public issue.

Include:

- affected commit/version;
- deployment mode (`stdio` or `http`);
- minimal reproduction steps;
- expected and observed behavior;
- redacted logs or requests; and
- your suggested severity and impact.

## Credential response

If a real credential is accidentally committed or disclosed:

1. rotate it immediately;
2. stop public exposure and restrict the firewall;
3. remove it from current files and Git history where appropriate; and
4. do not assume deletion alone invalidates a copied credential.
