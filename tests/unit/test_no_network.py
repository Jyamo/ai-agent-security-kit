"""Tests can't reach the network, and can't hide that they tried."""
from pathlib import Path

import pytest

CONFTEST = (Path(__file__).resolve().parents[1] / "conftest.py").read_text()


@pytest.mark.parametrize(
    "attempt",
    [
        "socket.create_connection(('127.0.0.1', 9))",
        "socket.socket().connect_ex(('192.0.2.1', 9))",
        "socket.getaddrinfo('example.com', 443)",
        "socket.socket(type=socket.SOCK_DGRAM).sendto(b'x', ('192.0.2.1', 9))",
        "urllib.request.urlopen('https://example.com', timeout=1)",
    ],
)
def test_network_use_fails_the_test_even_when_the_error_is_hidden(pytester, attempt):
    pytester.makeconftest(CONFTEST)
    pytester.makepyfile(
        f"""
        import socket, urllib.request

        def test_hides_the_error():
            try:
                {attempt}
            except Exception:
                pass
        """
    )
    result = pytester.runpytest_subprocess()
    assert result.ret == 1
    result.stdout.fnmatch_lines(["*the test tried to use the network*"])
