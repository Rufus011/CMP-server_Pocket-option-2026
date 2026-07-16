"""Shared offline test scaffolding.

`FakeTransport` stands in for the real `Transport`: it never opens a socket, it
records every `emit()`, and `feed()` pushes an inbound event straight into the
client's dispatcher. `is_demo` is honoured faithfully (parsed from the SSID, or an
explicit ``demo=`` override) so the live-trading safety guard can be tested.
"""
from __future__ import annotations

import pytest

from cmp_server_pocket_option_2026._transport import parse_ssid
from cmp_server_pocket_option_2026.client import AsyncPocketOption

DEMO_SSID = '42["auth",{"session":"test","isDemo":1,"uid":1,"platform":1}]'
LIVE_SSID = '42["auth",{"session":"test","isDemo":0,"uid":1,"platform":1}]'


class FakeTransport:
    """In-memory stand-in for Transport — no network."""

    def __init__(self, ssid, *, demo=None, **kwargs):
        _, parsed_demo, _ = parse_ssid(ssid)
        self.is_demo = parsed_demo if demo is None else demo
        self.emitted: list = []
        self._dispatcher = None

    def set_dispatcher(self, dispatcher):
        self._dispatcher = dispatcher

    async def emit(self, event, data=None):
        self.emitted.append((event, data))

    async def disconnect(self):
        pass

    async def feed(self, event, data):
        """Push an inbound event into the client as if the server sent it."""
        await self._dispatcher(event, data)


@pytest.fixture
def make_po(monkeypatch):
    """Factory: build an AsyncPocketOption backed by FakeTransport.

    Usage: ``po = make_po()`` (demo) or ``make_po(LIVE_SSID, allow_real=True)``.
    """
    monkeypatch.setattr("cmp_server_pocket_option_2026.client.Transport", FakeTransport)

    def _make(ssid: str = DEMO_SSID, **kwargs) -> AsyncPocketOption:
        return AsyncPocketOption(ssid, **kwargs)

    return _make


@pytest.fixture
def po(make_po):
    """A ready demo client on the fake transport."""
    return make_po()
