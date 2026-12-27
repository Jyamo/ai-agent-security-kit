# 0005. Check who a token was issued for, twice

**Status:** Accepted

## Context

A token can be genuine and still be meant for another server. If this server accepts it, anyone
who holds a token for, say, a calendar service can read support tickets. The MCP specification
forbids that: "MCP servers **MUST** only accept tokens specifically intended for themselves"
([Security considerations, 2026-07-28](https://github.com/modelcontextprotocol/modelcontextprotocol/blob/aa5ff743903c20d5e6af50f16eeb0418705ea063/docs/specification/2026-07-28/basic/authorization/security-considerations.mdx)).

The Python SDK has a setting for this, `validate_token_resource`, but it is easy to misread:

- **It is off unless it is set.** In version 2.4.0, "leaving it unset warns and behaves as False"
  ([settings.py](https://github.com/modelcontextprotocol/python-sdk/blob/4e6c17e5f16069c97778cdffe673e6fe2fafcaf7/src/mcp/server/auth/settings.py)).
- **It doesn't read the token.** It compares the server's address with whatever the token verifier
  reports. The MCP guide warns about this: "Keep its `audience` argument, because
  `validate_token_resource` doesn't look at the token"
  ([Authorization guide](https://github.com/modelcontextprotocol/modelcontextprotocol/blob/aa5ff743903c20d5e6af50f16eeb0418705ea063/docs/docs/2026-07-28/tutorials/security/authorization.mdx)).

## Decision

- [`tokens.py`](../../src/agentkit/server/tokens.py) checks the signature, issuer, expiry and audience.
  The algorithm is fixed, and every claim the server uses must be present.
- The setting is on as well, and the verifier reports the audience that is really in the token. If a
  later change breaks one check, the other still refuses the token.
- The caller's name, company and scopes come only from the verified token, never from an argument.

## Alternatives considered

- **Only the SDK setting.** One line. Rejected: it trusts the verifier, so a careless verifier
  makes it useless.
- **Only the verifier.** Enough today. Rejected: one mistake in one line would open the server.
- **Ask the login service about each token (introspection).** It also catches revoked tokens.
  Not chosen for the demo, because it needs a running login service.

## Consequences

- Each check is proven separately in the `control-removal` job.
- **Accepted downside: a token that lists several servers is refused.** Some login services issue
  those, and would need a change in configuration.
- **Accepted downside: a stolen or revoked token works until it expires.** Short lifetimes limit this.
- **Accepted downside: the demo is given one public key.** A real server fetches keys from its login
  service, and has to handle key rotation and outages.
