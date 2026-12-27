"""The audit log: one JSON object per line. See docs/adr/0009.

Every call is written down before it runs. If that fails, it doesn't run. The log is also the only
place that says why a call was refused.
"""
import hashlib
import hmac
import json
import logging
import os
import secrets
from collections.abc import Collection, Iterator, Mapping
from contextlib import contextmanager
from datetime import UTC, datetime
from pathlib import Path
from typing import Any

from agentkit.caller import Caller
from agentkit.refusal import Refused


class AuditLog:
    def __init__(self, path: Path, key: bytes) -> None:
        if len(key) < 32:
            raise ValueError("the audit key needs at least 32 bytes")
        self._path, self._key = path, key

    @contextmanager
    def call(
        self, caller: Caller, action: str, arguments: Mapping[str, Any], clear: Collection[str] = ()
    ) -> Iterator[dict[str, Any]]:
        """Record a call before and after it runs. Yields a dict for details to add to the second entry.

        Every argument is redacted unless `clear` names it.
        """
        entry = {
            "call": secrets.token_hex(8),
            "caller": caller.name, "client": caller.client, "customer": caller.customer,
            "action": action,
        }
        shown = {name: value if name in clear else self.redact(value) for name, value in arguments.items()}
        self._write_or_refuse(entry | {"event": "started", "arguments": shown})
        details: dict[str, Any] = {}
        outcome = "crashed"
        try:
            yield details
            outcome = "done"
        except Refused as refusal:
            outcome, details["reason"] = "refused", str(refusal)
            raise
        finally:
            # If this fails, the caller gets an error although the call ran. The first entry shows it.
            self._write(entry | {"event": "finished", "outcome": outcome} | details)

    def refused(self, caller: Caller, action: str, content: object, reason: str, **details: int | None) -> None:
        """Record a call that was refused before it started. `content` can be anything; it is redacted."""
        self._write_or_refuse({
            "caller": caller.name, "client": caller.client, "customer": caller.customer,
            "action": action, "event": "refused", "content": self.redact(content), "reason": reason,
        } | details)

    def redact(self, value: object) -> str:
        """A keyed fingerprint. Equal values look equal, and only someone with the key can test a guess."""
        digest = hmac.new(self._key, json.dumps(value).encode(), hashlib.sha256).hexdigest()
        return f"redacted:{digest[:16]}"

    def _write_or_refuse(self, entry: Mapping[str, Any]) -> None:
        try:
            self._write(entry)
        except OSError:
            logging.getLogger("agentkit").exception("the audit log can't be written; calls are refused")
            raise Refused("the audit log can't be written") from None

    def _write(self, entry: Mapping[str, Any]) -> None:
        # JSON escapes line breaks, so a value can't start an entry of its own.
        line = (json.dumps({"time": datetime.now(UTC).isoformat()} | entry) + "\n").encode()
        file = os.open(self._path, os.O_WRONLY | os.O_APPEND | os.O_CREAT, 0o600)
        try:
            size = os.fstat(file).st_size
            if os.write(file, line) != len(line):
                os.ftruncate(file, size)  # half a line would spoil the next entry too
                raise OSError("the disk is full")
            os.fsync(file)
        finally:
            os.close(file)
