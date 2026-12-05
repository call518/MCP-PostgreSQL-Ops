"""main() passes the expected transport arguments to mcp.run(). Offline."""
import pytest

from mcp_postgresql_ops import mcp_main


@pytest.mark.parametrize(
    ("argv", "expected"),
    [
        (
            ["--type", "streamable-http", "--host", "127.0.0.1", "--port", "8123"],
            {
                "transport": "streamable-http",
                "host": "127.0.0.1",
                "port": 8123,
                "stateless_http": True,
            },
        ),
        (["--type", "stdio"], {"transport": "stdio"}),
    ],
)
def test_main_run_arguments(monkeypatch: pytest.MonkeyPatch, argv, expected):
    calls = []
    monkeypatch.setattr(mcp_main.mcp, "run", lambda **kw: calls.append(kw))
    monkeypatch.setattr(mcp_main.mcp, "auth", None)
    monkeypatch.delenv("REMOTE_AUTH_ENABLE", raising=False)

    mcp_main.main(argv)

    assert calls == [expected]
