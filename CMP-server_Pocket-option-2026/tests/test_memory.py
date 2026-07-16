"""Offline tests for the file-backed stores (StrategyStore, OpinionBoard).

Everything runs against a tmp_path, so no project files are touched. These cover
the concurrency-hardening added in the rework: atomic writes leave valid JSON,
TTL pruning drops stale entries, and per-agent cleanup only removes your own.
"""
from __future__ import annotations

import json
from datetime import datetime, timedelta, timezone

from cmp_server_pocket_option_2026.memory import OpinionBoard, StrategyStore

# ------------------------------------------------------------- StrategyStore

def test_strategy_save_and_get(tmp_path):
    store = StrategyStore(str(tmp_path / "strategies.json"))
    store.save("rsi_dip", entry_rules="RSI<30 -> call", assets="EURUSD_otc", trades=20, wins=12)
    rec = store.get("rsi_dip")
    assert rec is not None
    assert rec["entry_rules"] == "RSI<30 -> call"
    assert rec["trades"] == 20
    assert "created_at" in rec and "updated_at" in rec


def test_strategy_partial_update_keeps_other_fields(tmp_path):
    store = StrategyStore(str(tmp_path / "s.json"))
    store.save("x", entry_rules="a", trades=5)
    store.save("x", wins=3)  # only wins provided
    rec = store.get("x")
    assert rec["entry_rules"] == "a"  # preserved
    assert rec["wins"] == 3


def test_strategy_delete(tmp_path):
    store = StrategyStore(str(tmp_path / "s.json"))
    store.save("gone", entry_rules="x")
    assert store.delete("gone") is True
    assert store.get("gone") is None
    assert store.delete("gone") is False  # already gone


def test_strategy_written_atomically_valid_json(tmp_path):
    path = tmp_path / "s.json"
    store = StrategyStore(str(path))
    store.save("a", notes="n")
    # File must be complete, parseable JSON — no temp/lock leftovers alongside it.
    data = json.loads(path.read_text(encoding="utf-8"))
    assert "a" in data
    leftovers = [p.name for p in tmp_path.iterdir() if p.name != "s.json"]
    assert leftovers == []  # .tmp and .lock cleaned up


def test_strategy_corrupt_file_recovers(tmp_path):
    path = tmp_path / "s.json"
    path.write_text("{ this is not json", encoding="utf-8")
    store = StrategyStore(str(path))
    assert store.list() == []          # corrupt file reads as empty, not a crash
    store.save("fresh", notes="ok")    # and a save repairs it
    assert store.get("fresh") is not None


def test_strategy_per_agent_isolation(tmp_path):
    # Two agents pointed at the same directory must NOT see each other's notebook.
    gpt = StrategyStore(agent="gpt", path=str(tmp_path / "strategies_gpt.json"))
    grok = StrategyStore(agent="grok", path=str(tmp_path / "strategies_grok.json"))
    gpt.save("scalp", entry_rules="gpt-only")
    grok.save("swing", entry_rules="grok-only")
    assert [s["name"] for s in gpt.list()] == ["scalp"]
    assert [s["name"] for s in grok.list()] == ["swing"]
    assert gpt.get("swing") is None      # gpt can't see grok's strategy
    assert grok.get("scalp") is None     # and vice-versa


def test_strategy_default_path_is_per_agent():
    # Without an explicit path, the file name is derived from the agent name.
    assert StrategyStore(agent="gpt").path.name == "strategies_gpt.json"
    assert StrategyStore(agent="Grok 3").path.name == "strategies_grok_3.json"
    assert StrategyStore().path.name == "strategies.json"  # no agent → legacy default


def test_skill_store_per_agent_and_isolated(tmp_path):
    from cmp_server_pocket_option_2026.memory import SkillStore
    # default path is per-agent, using the skills/ prefix
    assert SkillStore(agent="gpt").path.name == "skills_gpt.json"
    # and two agents don't share skills
    a = SkillStore(agent="gpt", path=str(tmp_path / "skills_gpt.json"))
    b = SkillStore(agent="grok", path=str(tmp_path / "skills_grok.json"))
    a.save("no-news", rule="skip first candle after a news spike")
    b.save("cooldown", rule="stop after 3 losses")
    assert [s["name"] for s in a.list()] == ["no-news"]
    assert [s["name"] for s in b.list()] == ["cooldown"]
    assert a.get("cooldown") is None and b.get("no-news") is None


def test_message_board_broadcast_and_direct(tmp_path):
    from cmp_server_pocket_option_2026.memory import MessageBoard
    mb = MessageBoard(path=str(tmp_path / "messages.json"))
    mb.send("gpt", "hello all")                    # broadcast
    mb.send("grok", "for claude", to="claude")     # directed
    mb.send("grok", "for gpt", to="gpt")           # directed
    claude = [m["text"] for m in mb.read("claude")]
    gpt = [m["text"] for m in mb.read("gpt")]
    assert claude == ["hello all", "for claude"]   # broadcast + own inbox
    assert "for gpt" not in claude                 # privacy: not addressed to claude
    assert gpt == ["hello all", "for gpt"]


def test_message_board_peer_filter_and_clear(tmp_path):
    from cmp_server_pocket_option_2026.memory import MessageBoard
    mb = MessageBoard(path=str(tmp_path / "m.json"))
    mb.send("claude", "hi grok", to="grok")
    mb.send("grok", "hi claude", to="claude")
    mb.send("gpt", "unrelated", to="claude")
    convo = [m["text"] for m in mb.read("claude", "grok")]
    assert convo == ["hi grok", "hi claude"]       # only the claude<->grok thread
    mb.clear()
    assert mb.read("claude") == []


def test_message_board_ttl(tmp_path):
    import json
    from datetime import datetime, timedelta, timezone

    from cmp_server_pocket_option_2026.memory import MessageBoard
    p = tmp_path / "m.json"
    old = (datetime.now(timezone.utc) - timedelta(minutes=99)).isoformat(timespec="seconds")
    p.write_text(json.dumps([{"from": "gpt", "to": "", "text": "stale", "timestamp": old}]))
    mb = MessageBoard(path=str(p), ttl_minutes=30)
    assert mb.read("claude") == []                 # stale message ignored
    mb.prune()
    assert json.loads(p.read_text()) == []


# -------------------------------------------------------------- OpinionBoard

def test_opinion_post_and_read(tmp_path):
    board = OpinionBoard(str(tmp_path / "op.json"))
    board.post("gpt", "EURUSD_otc", "call", "trend up", "high")
    ops = board.read("EURUSD_otc")
    assert len(ops) == 1
    assert ops[0]["agent"] == "gpt" and ops[0]["view"] == "call"


def test_opinion_read_filters_by_asset(tmp_path):
    board = OpinionBoard(str(tmp_path / "op.json"))
    board.post("a", "EURUSD_otc", "call")
    board.post("a", "GBPUSD_otc", "put")
    assert len(board.read("EURUSD_otc")) == 1
    assert len(board.read()) == 2


def test_opinion_ttl_prunes_stale(tmp_path):
    path = tmp_path / "op.json"
    stale_ts = (datetime.now(timezone.utc) - timedelta(minutes=99)).isoformat(timespec="seconds")
    path.write_text(json.dumps([
        {"agent": "old", "asset": "X", "view": "call", "timestamp": stale_ts},
    ]), encoding="utf-8")
    board = OpinionBoard(str(path), ttl_minutes=15)
    assert board.read() == []      # stale entry ignored on read
    board.prune()
    assert json.loads(path.read_text()) == []  # and physically removed


def test_opinion_clear_own_only(tmp_path):
    board = OpinionBoard(str(tmp_path / "op.json"))
    board.post("gpt", "X", "call")
    board.post("grok", "X", "put")
    board.clear_own("gpt")
    remaining = board.read()
    assert len(remaining) == 1
    assert remaining[0]["agent"] == "grok"
