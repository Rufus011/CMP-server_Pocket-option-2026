"""Offline tests for the pure parsing/decoding layer — no network, no SSID.

These lock down the fragile bits: the positional ``updateAssets`` layout, the
binary ``451-`` decode, SSID frame parsing, and direction coercion. If
PocketOption ever reorders a wire array, one of these fails loudly instead of the
client silently mis-parsing live data.
"""
from __future__ import annotations

import json

import pytest

from cmp_server_pocket_option_2026._transport import _decode, parse_ssid
from cmp_server_pocket_option_2026.exceptions import AuthenticationError
from cmp_server_pocket_option_2026.models import Asset, Balance, Candle, Deal, Direction

# ------------------------------------------------------------------- parse_ssid

def test_parse_ssid_full_frame():
    frame = '42["auth",{"session":"abc","isDemo":1,"uid":123,"platform":1}]'
    auth, is_demo, uid = parse_ssid(frame)
    assert auth["session"] == "abc"
    assert is_demo is True
    assert uid == 123


def test_parse_ssid_bare_auth_object():
    auth, is_demo, uid = parse_ssid('{"session":"x","isDemo":0,"uid":7}')
    assert auth["session"] == "x"
    assert is_demo is False
    assert uid == 7


def test_parse_ssid_forwarded_verbatim():
    # Unknown future fields must survive untouched so we never fall out of sync.
    frame = '42["auth",{"session":"x","isDemo":1,"uid":1,"platform":1,"isOptimized":true}]'
    auth, _, _ = parse_ssid(frame)
    assert auth["isOptimized"] is True


@pytest.mark.parametrize("bad", ["", "not json", '42["notauth",{}]', '42["auth",{"nope":1}]'])
def test_parse_ssid_rejects_garbage(bad):
    with pytest.raises(AuthenticationError):
        parse_ssid(bad)


# ---------------------------------------------------------------------- _decode

def test_decode_bytes_json():
    raw = json.dumps({"a": 1, "b": [2, 3]}).encode("utf-8")
    assert _decode(raw) == {"a": 1, "b": [2, 3]}


def test_decode_is_recursive_and_idempotent():
    nested = {"x": json.dumps([1, 2]).encode(), "y": "plain"}
    out = _decode(nested)
    assert out == {"x": [1, 2], "y": "plain"}
    assert _decode(out) == out  # running it twice changes nothing


def test_decode_non_utf8_passes_through():
    blob = b"\xff\xfe\x00"
    assert _decode(blob) == blob  # undecodable bytes are returned unchanged


# ----------------------------------------------------------------- Direction

@pytest.mark.parametrize("value", ["call", "CALL", "up", "buy", "higher", 0, "0", Direction.CALL])
def test_direction_coerce_call(value):
    assert Direction.coerce(value) is Direction.CALL


@pytest.mark.parametrize("value", ["put", "down", "sell", "lower", 1, "1", Direction.PUT])
def test_direction_coerce_put(value):
    assert Direction.coerce(value) is Direction.PUT


def test_direction_rejects_bool():
    # bool is an int subclass; treating True as 1 (put) would be a silent trap.
    with pytest.raises(ValueError):
        Direction.coerce(True)


def test_direction_command_roundtrip():
    assert Direction.CALL.command == 0
    assert Direction.PUT.command == 1


# --------------------------------------------------------------------- Candle

def test_candle_from_row():
    # verified layout: [time, open, close, high, low, volume]
    c = Candle.from_row([1_700_000_000, 1.10, 1.12, 1.13, 1.09, 42])
    assert c.time == 1_700_000_000
    assert (c.open, c.close, c.high, c.low, c.volume) == (1.10, 1.12, 1.13, 1.09, 42.0)


def test_candle_row_without_volume_defaults_zero():
    c = Candle.from_row([1, 1.0, 1.0, 1.0, 1.0])
    assert c.volume == 0.0


# ---------------------------------------------------------------------- Asset

def _asset_row():
    """A realistic positional updateAssets row (indices verified from captured data)."""
    row = [None] * 16
    row[0] = 66              # id
    row[1] = "EURUSD_otc"    # symbol
    row[2] = "EUR/USD OTC"   # name
    row[3] = "currency"      # type
    row[5] = 92              # payout %
    row[14] = 1              # is_active
    row[15] = [{"time": 60}, {"time": 300}, {"time": 60}]  # expirations (dup + unsorted)
    return row


def test_asset_from_row_maps_positions():
    a = Asset.from_row(_asset_row())
    assert a.id == 66
    assert a.symbol == "EURUSD_otc"
    assert a.type == "currency"
    assert a.payout == 92
    assert a.is_active is True
    assert a.is_otc is True


def test_asset_expirations_sorted_and_deduped():
    a = Asset.from_row(_asset_row())
    assert a.expirations == [60, 300]  # deduped + ascending


def test_asset_short_row_is_safe():
    # A truncated row must not raise — missing cells fall back to defaults.
    a = Asset.from_row([1, "X", "x", "currency"])
    assert a.symbol == "X"
    assert a.is_active is False
    assert a.expirations == []


# --------------------------------------------------------------------- Deal

def test_deal_camelcase_aliases():
    raw = {
        "id": "d1", "asset": "EURUSD_otc", "amount": 1.0, "command": 0,
        "profit": 0.92, "percentProfit": 92, "openPrice": 1.1, "closePrice": 1.2,
        "openTimestamp": 100, "closeTimestamp": 160, "requestId": 555, "isDemo": 1,
    }
    d = Deal.model_validate(raw)
    assert d.request_id == 555
    assert d.percent_profit == 92
    assert d.open_timestamp == 100 and d.close_timestamp == 160
    assert d.direction is Direction.CALL
    assert d.is_closed is True
    assert d.won is True


def test_deal_open_has_no_result_yet():
    d = Deal.model_validate({"id": "d", "asset": "X", "amount": 1, "command": 1})
    assert d.is_closed is False
    assert d.won is None
    assert d.direction is Direction.PUT


def test_balance_alias_and_extra_allowed():
    b = Balance.model_validate({"balance": 9998.5, "isDemo": 1, "somethingNew": "x"})
    assert b.balance == 9998.5
    assert b.is_demo is True  # extra field didn't break parsing
