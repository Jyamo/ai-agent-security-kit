"""How a call is refused: the reason always goes to the audit log. Who else gets it is in docs/adr/0011."""
REFUSED = "refused"  # all that a model, or anyone else who calls a tool, gets to read


class Refused(Exception):
    """This call isn't allowed. The reason must be a fixed text, because the audit log shows it as it is."""


class RefusedApprover(Refused):
    """An approver can't decide this, and may read the reason. Only the approval app shows it."""
