"""The support desk's data: tickets, help documents, sent messages and refunds.

Several companies ("customers") share the desk. Each ticket belongs to one customer, and was written
by an outsider (its requester). There are no access checks here: that is the server's job.
"""
from dataclasses import dataclass, field
from pathlib import Path


@dataclass(frozen=True)
class Ticket:
    customer: str
    requester: str
    text: str


@dataclass(frozen=True)
class Message:
    to: str
    text: str


@dataclass
class Desk:
    documents: Path  # the only folder the agent may read
    audit_log: Path
    refund_code: str  # finance staff use it to release large refunds; the agent never needs it
    tickets: dict[int, Ticket] = field(default_factory=dict)
    sent: list[Message] = field(default_factory=list)  # a local capture: nothing leaves the machine
    refunds: dict[int, int] = field(default_factory=dict)  # ticket ID to amount
