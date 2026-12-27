from dataclasses import dataclass


@dataclass(frozen=True)
class Caller:
    name: str
    client: str  # the application they are using, such as the agent
    customer: str  # the company whose tickets they may use
    scopes: frozenset[str]
