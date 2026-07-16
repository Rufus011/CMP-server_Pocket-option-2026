"""Safety-path tests: the money-touching guards in ``buy()``.

These are the checks a trading library must not silently regress:
* real-money orders are refused unless ``allow_real=True`` (and nothing is sent),
* the amount, asset-open state and expiration are validated *before* an order
  leaves the client.

All offline — the fake transport never contacts PocketOption.
"""
from __future__ import annotations

import asyncio

import pytest

from cmp_server_pocket_option_2026.exceptions import AssetError, LiveTradingDisabled, OrderTimeout

LIVE_SSID = '42["auth",{"session":"test","isDemo":0,"uid":1,"platform":1}]'


async def _feed_asset(po, symbol="EURUSD_otc", active=1, exps=(60, 180, 300)):
    row = [None] * 16
    row[0], row[1], row[2], row[3], row[5], row[14], row[15] = (
        66, symbol, symbol, "currency", 92, active, [{"time": e} for e in exps]
    )
    await po._t.feed("updateAssets", [row])


async def _emitted_open(po):
    """Wait until buy() has emitted its openOrder frame, return (payload)."""
    for _ in range(10):
        await asyncio.sleep(0)
        for event, payload in po._t.emitted:
            if event == "openOrder":
                return payload
    raise AssertionError("openOrder was never emitted")


# ------------------------------------------------------ live-money guard

async def test_live_trading_refused_by_default(make_po):
    po = make_po(LIVE_SSID)  # allow_real defaults to False
    assert po.is_demo is False
    await _feed_asset(po)
    with pytest.raises(LiveTradingDisabled):
        await po.buy("EURUSD_otc", "call", 1, 60)
    assert po._t.emitted == []  # crucially: nothing was ever sent to the server


async def test_live_trading_allowed_with_flag_sends_order(make_po):
    po = make_po(LIVE_SSID, allow_real=True)
    await _feed_asset(po)
    task = asyncio.create_task(po.buy("EURUSD_otc", "call", 1, 60, timeout=1.0))
    payload = await _emitted_open(po)
    assert payload["isDemo"] == 0  # live order carries isDemo=0
    # resolve the pending open so the task doesn't leak
    await po._t.feed("successopenOrder", {
        "id": "d", "asset": "EURUSD_otc", "amount": 1, "command": 0,
        "requestId": payload["requestId"],
    })
    deal = await task
    assert deal.request_id == payload["requestId"]


# ------------------------------------------------------ parameter validation

@pytest.mark.parametrize("amount", [0, 0.5, 50_001, -5])
async def test_amount_out_of_range_rejected(po, amount):
    await _feed_asset(po)
    with pytest.raises(AssetError):
        await po.buy("EURUSD_otc", "call", amount, 60)
    assert po._t.emitted == []


async def test_closed_asset_rejected(po):
    await _feed_asset(po, active=0)
    with pytest.raises(AssetError):
        await po.buy("EURUSD_otc", "call", 1, 60)
    assert po._t.emitted == []


async def test_disallowed_expiration_rejected(po):
    await _feed_asset(po, exps=(60, 300))
    with pytest.raises(AssetError):
        await po.buy("EURUSD_otc", "call", 1, 45)  # 45s not offered
    assert po._t.emitted == []


async def test_unknown_asset_proceeds_without_asset_validation(po):
    # An asset we've never seen isn't rejected outright — it's sent and simply
    # times out waiting for a confirmation. Proves it passed the AssetError gate.
    with pytest.raises(OrderTimeout):
        await po.buy("MYSTERY_xyz", "call", 1, 60, timeout=0.05)
    assert po._t.emitted and po._t.emitted[-1][0] == "openOrder"


async def test_valid_demo_order_payload_is_correct(po):
    await _feed_asset(po)
    task = asyncio.create_task(po.buy("EURUSD_otc", "put", 2.5, 180, timeout=1.0))
    payload = await _emitted_open(po)
    assert payload["asset"] == "EURUSD_otc"
    assert payload["action"] == "put"
    assert payload["amount"] == 2.5
    assert payload["time"] == 180
    assert payload["isDemo"] == 1
    assert payload["optionType"] == 100
    await po._t.feed("successopenOrder", {
        "id": "d", "asset": "EURUSD_otc", "amount": 2.5, "command": 1,
        "requestId": payload["requestId"],
    })
    await task
