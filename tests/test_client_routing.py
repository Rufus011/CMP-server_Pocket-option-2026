"""Offline tests for the client's event router and event-driven price path.

The fake transport and the `po` fixture live in conftest.py. Here we feed
captured-shape events into the client and assert it routes them correctly, all
without opening a socket.
"""
from __future__ import annotations

import asyncio


async def test_balance_routed_and_awaited(po):
    await po._t.feed("successupdateBalance", {"balance": 5000.0, "isDemo": 1})
    bal = await po.get_balance(timeout=1.0)
    assert bal.balance == 5000.0
    assert bal.is_demo is True


async def test_assets_parsed_and_filtered(po):
    row = [None] * 16
    row[0], row[1], row[2], row[3], row[5], row[14], row[15] = (
        66, "EURUSD_otc", "EUR/USD OTC", "currency", 92, 1, [{"time": 60}]
    )
    closed = [None] * 16
    closed[0], closed[1], closed[2], closed[3], closed[5], closed[14], closed[15] = (
        1, "EURUSD", "EUR/USD", "currency", 80, 0, [{"time": 60}]
    )
    await po._t.feed("updateAssets", [row, closed])
    assert po.asset("EURUSD_otc") is not None
    assert len(po.assets(active_only=True)) == 1     # closed one dropped
    assert len(po.assets()) == 2


async def test_open_order_resolves_pending_future(po):
    # register a pending open like buy() would, then feed the confirmation
    loop = asyncio.get_running_loop()
    fut = loop.create_future()
    po._pending_open[555] = fut
    await po._t.feed("successopenOrder", {
        "id": "d1", "asset": "EURUSD_otc", "amount": 1, "command": 0, "requestId": 555,
    })
    deal = await asyncio.wait_for(fut, 1.0)
    assert deal.id == "d1" and deal.request_id == 555


async def test_wait_price_is_event_driven(po):
    # No polling: wait_price returns the instant a tick is fed.
    task = asyncio.create_task(po.wait_price("EURUSD_otc", timeout=2.0))
    await asyncio.sleep(0)  # let the waiter register + subscribe
    await po._t.feed("updateStream", [["EURUSD_otc", 1_700_000_000, 1.2345]])
    price = await task
    assert price == 1.2345
    # it also subscribed through the transport
    assert ("subscribeSymbol", "EURUSD_otc") in po._t.emitted


async def test_wait_price_returns_cached_without_waiting(po):
    await po._t.feed("updateStream", [["GBPUSD_otc", 1, 1.5]])
    assert await po.wait_price("GBPUSD_otc", timeout=0.01) == 1.5


async def test_stats_over_closed_deals(po):
    await po._t.feed("updateClosedDeals", [
        {"id": "a", "asset": "X", "amount": 1, "command": 0, "profit": 0.9},
        {"id": "b", "asset": "X", "amount": 1, "command": 1, "profit": -1.0},
        {"id": "c", "asset": "X", "amount": 1, "command": 0, "profit": 0.9},
    ])
    s = po.stats()
    assert s["trades"] == 3
    assert s["wins"] == 2 and s["losses"] == 1
    assert round(s["win_rate"], 3) == 0.667
    assert s["net_profit"] == 0.8


async def test_history_newest_first_and_limited(po):
    await po._t.feed("updateClosedDeals", [
        {"id": "a", "asset": "X", "amount": 1, "command": 0, "profit": 1, "closeTimestamp": 100},
        {"id": "b", "asset": "X", "amount": 1, "command": 0, "profit": 1, "closeTimestamp": 300},
        {"id": "c", "asset": "X", "amount": 1, "command": 0, "profit": 1, "closeTimestamp": 200},
    ])
    hist = po.history(limit=2)
    assert [d.id for d in hist] == ["b", "c"]  # newest close first, capped at 2
