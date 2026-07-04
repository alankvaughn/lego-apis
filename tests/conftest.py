from __future__ import annotations

import socket

import pytest


def pytest_configure(config: pytest.Config) -> None:
    config.addinivalue_line(
        "markers",
        "allow_network: permit network access for an explicitly marked test",
    )


@pytest.fixture(autouse=True)
def block_network_access(monkeypatch: pytest.MonkeyPatch, request: pytest.FixtureRequest) -> None:
    if request.node.get_closest_marker("allow_network") is not None:
        return

    def blocked(*args: object, **kwargs: object) -> None:
        raise RuntimeError("network access blocked in tests")

    monkeypatch.setattr(socket.socket, "connect", blocked)
    monkeypatch.setattr(socket, "create_connection", blocked)
