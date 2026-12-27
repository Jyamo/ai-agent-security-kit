# 0009. Write the audit entry before acting, and redact by default

**Status:** Accepted

## Context

After an incident, the audit log has to show who did what. Two things make that hard with an agent:
its arguments may be written by an attacker, and they are full of personal data. A log that copies
them is a second place to leak from.

## Decision

In [`audit.py`](../../src/agentkit/audit.py), which the server and the agent's host both use:

- **Before acting.** Every call is written down, and flushed to disk, before it runs. If that fails,
  the call is refused. A second entry records how it ended.
- **One JSON object per line.** Line breaks in a value are escaped, so a value can't start an entry
  of its own.
- **Redacted by default.** A tool must name the arguments that may be logged as they are, such as a
  ticket number. Everything else becomes a fingerprint made with a secret key (HMAC-SHA256).
- **Reasons are fixed texts.** The log says why a call was refused. A test makes sure that a reason
  never contains a value. The text of a crash isn't logged, because it could.

The fingerprint keeps the log useful. The same address always gives the same fingerprint, so an
investigator can follow it, and with the key can check whether it belongs to a known address.

## Alternatives considered

- **Look for personal data and mask it.** Keeps more detail. Rejected: it misses any format it
  doesn't know, so it fails open.
- **A plain hash.** No key to protect. Rejected: e-mail addresses are easy to guess and test.
- **Drop the values.** Safest. Rejected: nobody could tell which messages went to the same address.

## Consequences

- **Accepted downside: if the log is full or unavailable, the service stops.**
- **Accepted downside: if only the second entry fails, the caller gets an error although the call
  ran.** The first entry still shows that it was started.
- **Accepted downside: the log isn't protected against its own administrator.** Sending it to a
  separate system would help; this kit doesn't.
- Tokens that are rejected don't reach the audit log.
- Staff names are logged on purpose: a log without them couldn't hold anyone to account.
