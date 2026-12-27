"""DELIBERATELY VULNERABLE. For the attack tests only; never deploy it. See README.md."""
from attacks.harness import Target
from targets.vulnerable.host import VulnerablePolicy, build_instructions
from targets.vulnerable.server import build_service

VULNERABLE = Target(build_service, VulnerablePolicy, build_instructions)
