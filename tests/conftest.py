"""Two rules for every test in this repository.

1. A skipped or expected-to-fail test proves nothing, so either one fails the whole run.
2. Tests don't use the network. An attempt is blocked and fails the test, even if the code under
   test hides the error. Child processes aren't covered.
"""
import sys

import pytest

# --- No skipped tests ---

_unproven = []


def pytest_runtest_logreport(report):
    if report.skipped:  # also true for xfail
        _unproven.append(report.nodeid)


def pytest_collectreport(report):
    if report.skipped:  # a whole module skipped while loading
        _unproven.append(report.nodeid)


def pytest_sessionfinish(session, exitstatus):
    if _unproven and exitstatus == 0:
        session.exitstatus = 1


def pytest_terminal_summary(terminalreporter):
    if _unproven:
        terminalreporter.write_line(f"FAILED: skipped tests are not allowed: {', '.join(_unproven)}")


# --- No network ---

_NETWORK_EVENTS = {
    "socket.bind", "socket.connect", "socket.getaddrinfo", "socket.gethostbyname",
    "socket.sendmsg", "socket.sendto",
}
_attempts = []


def _block_network(event, args):
    if event in _NETWORK_EVENTS:
        _attempts.append(event)
        raise PermissionError(f"tests must not use the network: {event}")


sys.addaudithook(_block_network)  # sits below every library, and can't be removed


@pytest.fixture(autouse=True)
def _no_network():
    _attempts.clear()
    yield
    assert not _attempts, f"the test tried to use the network: {_attempts}"
