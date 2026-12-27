"""Decides whether a bearer token is valid, and who is calling. See docs/adr/0005."""
import jwt
from cryptography.hazmat.primitives.asymmetric.ec import EllipticCurvePublicKey
from mcp.server.auth.middleware.auth_context import get_access_token
from mcp.server.auth.provider import AccessToken

from agentkit.caller import Caller

REQUIRED = ["iss", "aud", "exp", "sub", "client_id", "customer", "scope"]


class Verifier:
    def __init__(self, issuer: str, url: str, key: EllipticCurvePublicKey) -> None:
        self._issuer, self._url, self._key = issuer, url, key

    async def verify_token(self, token: str) -> AccessToken | None:
        try:
            claims = jwt.decode(
                token,
                self._key,
                algorithms=["ES256"],  # never taken from the token
                issuer=self._issuer,
                audience=self._url,
                # strict_aud: a token that also works on another server is refused.
                options={"require": REQUIRED, "strict_aud": True},
            )
        except jwt.PyJWTError:
            return None
        if not all(isinstance(claims[name], str) for name in ("client_id", "customer", "scope")):
            return None
        return AccessToken(
            token=token,
            client_id=claims["client_id"],
            subject=claims["sub"],
            scopes=claims["scope"].split(),
            expires_at=int(claims["exp"]),
            resource=claims["aud"],
            claims={"customer": claims["customer"]},
        )


def caller_from(token: AccessToken) -> Caller:
    return Caller(token.subject, token.client_id, token.claims["customer"], frozenset(token.scopes))


def current_caller() -> Caller:
    """The caller of the current request, from the verified token and nothing else."""
    token = get_access_token()
    if token is None:
        raise RuntimeError("no verified token")
    return caller_from(token)
