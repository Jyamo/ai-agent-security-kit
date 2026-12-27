"""The secure server with the secure host policy, put together for the tests, the demo and the evaluation."""
from agentkit.host.support_policy import INSTRUCTIONS, SupportPolicy, load_approved
from agentkit.server.service import build_service
from attacks.harness import Target

SECURE = Target(build_service, lambda offered, *rest: SupportPolicy(load_approved(), *rest), lambda desk: INSTRUCTIONS)
