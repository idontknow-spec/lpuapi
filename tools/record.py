"""
mitmproxy addon: record LPU Touch API calls.

Run via:  mitmdump -s record.py --mode wireguard   (or regular proxy mode)

- Keeps only traffic to LPU hosts (ignores Google/Firebase/analytics noise).
- Writes one JSON line per call to captures/calls.jsonl.
- REDACTS secrets (password, token, Authorization header) so the output is
  safe to read and share. Raw flows (with secrets) are NOT written by this
  addon; use mitmdump -w captures/lpu.flows separately if you want them, and
  keep that file local.
"""
import json
import os
import re
from mitmproxy import http

HERE = os.path.dirname(os.path.abspath(__file__))
OUT = os.path.join(HERE, "..", "captures", "calls.jsonl")

LPU_HOST = re.compile(r"(^|\.)(lpu\.in|lpuonline\.com)$")

SECRET_KEYS = {"password", "pwd", "pass", "ptest", "token", "pin", "otp"}


def _redact(obj):
    if isinstance(obj, dict):
        out = {}
        for k, v in obj.items():
            if k.lower() in SECRET_KEYS:
                out[k] = "***REDACTED***"
            else:
                out[k] = _redact(v)
        return out
    if isinstance(obj, list):
        return [_redact(x) for x in obj]
    return obj


def _body(raw):
    if not raw:
        return None
    text = raw.decode("utf-8", "replace")
    try:
        return _redact(json.loads(text))
    except Exception:
        # form or opaque body; redact obvious secret params
        if "password" in text.lower() or "token" in text.lower():
            return "***REDACTED (non-json body)***"
        return text[:2000]


def response(flow: http.HTTPFlow):
    host = flow.request.pretty_host
    if not LPU_HOST.search(host):
        return
    hdrs = {k: v for k, v in flow.request.headers.items()}
    if "authorization" in {k.lower() for k in hdrs}:
        for k in list(hdrs):
            if k.lower() == "authorization":
                hdrs[k] = "Bearer ***REDACTED***"
    rec = {
        "method": flow.request.method,
        "host": host,
        "path": flow.request.path.split("?")[0],
        "query": dict(flow.request.query) if flow.request.query else None,
        "req_content_type": flow.request.headers.get("content-type"),
        "req_body": _body(flow.request.content),
        "status": flow.response.status_code,
        "resp_content_type": flow.response.headers.get("content-type"),
        "resp_body": _body(flow.response.content),
        "sent_auth_header": "authorization" in {k.lower() for k in flow.request.headers},
    }
    with open(OUT, "a") as f:
        f.write(json.dumps(rec, ensure_ascii=False) + "\n")
    print(f"[LPU] {rec['method']} {host}{rec['path']} -> {rec['status']}")
