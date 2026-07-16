"""Secret-redaction tests.

The session token = full account access. It must never reach a log line or a
protocol dump. These lock that down for both paths:
* ``_redact`` — used when the auth frame is debug-logged, and
* ``_DumpRecorder`` — used when PO_DUMP records live traffic to disk.
"""
from __future__ import annotations

import json

from cmp_server_pocket_option_2026._transport import _DumpRecorder, _redact

# ------------------------------------------------------------------- _redact

def test_redact_masks_auth_secrets():
    out = _redact("auth", {"session": "SECRET", "uid": 42, "platform": 1, "isDemo": 1})
    assert out["session"] == "***"
    assert out["uid"] == "***"
    assert out["platform"] == 1   # non-secret fields survive
    assert out["isDemo"] == 1


def test_redact_leaves_non_auth_events_untouched():
    data = {"session": "not-really-a-secret-here", "x": 1}
    assert _redact("someEvent", data) is data  # unchanged for non-auth events


# --------------------------------------------------------------- _DumpRecorder

def test_dump_decodes_bytes_and_redacts_secrets(tmp_path):
    path = tmp_path / "dump.jsonl"
    rec = _DumpRecorder(str(path))
    # a binary (451-) body carrying a secret, plus a nested-secret dict
    body = json.dumps({"session": "SECRET", "uid": 7, "price": 1.2345}).encode("utf-8")
    rec.record("in", "successauth", body)
    rec.record("in", "someEvent", {"nested": {"token": "T", "keep": 9}})
    rec.close()

    lines = [json.loads(x) for x in path.read_text(encoding="utf-8").splitlines()]
    # bytes were decoded into a real dict, and secrets masked
    assert lines[0]["data"]["session"] == "***"
    assert lines[0]["data"]["uid"] == "***"
    assert lines[0]["data"]["price"] == 1.2345   # non-secret payload preserved
    # redaction is recursive
    assert lines[1]["data"]["nested"]["token"] == "***"
    assert lines[1]["data"]["nested"]["keep"] == 9


def test_dump_caps_updatestream_flood(tmp_path):
    path = tmp_path / "dump.jsonl"
    rec = _DumpRecorder(str(path), stream_cap=5)
    for i in range(20):
        rec.record("in", "updateStream", [[i, 1.0]])
    rec.close()

    lines = [json.loads(x) for x in path.read_text(encoding="utf-8").splitlines()]
    stream_lines = [x for x in lines if x["event"] == "updateStream"]
    assert len(stream_lines) == 5             # flood capped on disk
    # but the summary still counts everything seen
    assert dict(rec.summary())["updateStream"] == 20


def test_dump_full_stream_keeps_everything(tmp_path):
    path = tmp_path / "dump.jsonl"
    rec = _DumpRecorder(str(path), full_stream=True)
    for i in range(8):
        rec.record("in", "updateStream", [[i, 1.0]])
    rec.close()
    lines = [json.loads(x) for x in path.read_text(encoding="utf-8").splitlines()]
    assert len(lines) == 8   # nothing dropped when full_stream=True
