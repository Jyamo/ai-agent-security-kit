"""Approvals by a second person, kept on the server. See docs/adr/0008.

An approval is a record here, not something a client holds. The reference that a client gets only
names the record; nothing a client says can turn it into a yes.
"""
import secrets
import time
from collections.abc import Callable, Mapping
from dataclasses import dataclass
from typing import Any

from agentkit.caller import Caller
from agentkit.refusal import Refused, RefusedApprover

LIFETIME = 600  # seconds, from the request to the action
REMEMBERED = 3600  # seconds that an expired request is kept, to tell an approver what became of it
MAX_OPEN = 5  # undecided requests per person, so that approvers aren't flooded


@dataclass
class Request:
    reference: str
    requester: Caller
    tool: str
    arguments: Mapping[str, Any]
    record: object  # what the action is about, as the approver sees it
    expires_at: float
    approved: bool | None = None  # None until someone decides
    used: bool = False


class Approvals:
    def __init__(self, now: Callable[[], float] = time.time) -> None:
        self._now, self._requests = now, {}

    def ask(self, caller: Caller, tool: str, arguments: Mapping[str, Any], record: object) -> str:
        """Ask for approval of exactly this call. Asking again returns the same request."""
        mine = [request for request in self._current() if _same_person(request.requester, caller)]
        for request in mine:
            if (request.tool, request.arguments, request.record) == (tool, arguments, record):
                if request.approved is False:
                    raise Refused("this was already refused")
                return request.reference
        if sum(request.approved is None for request in mine) >= MAX_OPEN:
            raise Refused("too many requests are waiting for approval")
        reference = secrets.token_hex(8)
        self._requests[reference] = Request(reference, caller, tool, arguments, record, self._now() + LIFETIME)
        return reference

    def waiting_for(self, approver: Caller) -> list[Request]:
        return [r for r in self._current() if r.approved is None and r.requester.customer == approver.customer]

    def decide(self, approver: Caller, reference: str, approve: bool) -> None:
        request = self._requests.get(reference)
        if request is None or request.requester.customer != approver.customer:
            raise RefusedApprover("no such request")  # the same answer for another company's request
        if request.requester.client == approver.client:
            raise Refused("the application that asked can't also approve")  # it is the agent, so don't explain
        if _same_person(request.requester, approver):
            raise RefusedApprover("you can't approve your own request")
        if request.approved is not None:
            raise RefusedApprover("already decided")
        if request.expires_at <= self._now():
            raise RefusedApprover("expired")
        request.approved = approve

    def use(self, caller: Caller, reference: str, tool: str, arguments: Mapping[str, Any], record: object) -> None:
        """Use up an approval, or raise. The caller must act right after this, without waiting."""
        request = {request.reference: request for request in self._current()}.get(reference)
        if (
            request is None
            or request.approved is not True
            or not _same_person(request.requester, caller)
            or (request.tool, request.arguments) != (tool, arguments)
            or request.record != record  # it changed after the approver saw it
        ):
            raise Refused("this needs approval from a second person")
        request.used = True

    def _current(self) -> list[Request]:
        now = self._now()
        self._requests = {ref: r for ref, r in self._requests.items() if r.expires_at + REMEMBERED > now}
        return [request for request in self._requests.values() if request.expires_at > now and not request.used]


def _same_person(one: Caller, other: Caller) -> bool:
    return (one.name, one.customer) == (other.name, other.customer)
