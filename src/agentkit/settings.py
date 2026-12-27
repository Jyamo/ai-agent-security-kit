"""What a deployment has to provide."""
from dataclasses import dataclass

from cryptography.hazmat.primitives.asymmetric.ec import EllipticCurvePublicKey


@dataclass(frozen=True)
class Settings:
    issuer: str  # the login service
    issuer_key: EllipticCurvePublicKey
    server_url: str  # where agents connect; also the audience of their tokens
    approvals_url: str  # where approvers connect; also the audience of *their* tokens
    audit_key: bytes  # secret; without it, nobody can test guesses against the redacted log
