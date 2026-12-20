#!/usr/bin/env python3
"""Maintainer-triggered automation for one "Lab test request" GitHub issue.

The workflow only calls this after a maintainer has applied the `lab-run` label
(see .github/workflows/lab-auto.yml). It parses the issue form, validates the
request with the same lab_submit.validate() used everywhere else, runs one of
the existing allowlisted instruments, and writes a response plus a comment.

It is deliberately small: no arbitrary test_design is compiled or executed;
no preset other than demo/selftest is allowed; no push/merge is performed.
"""
from __future__ import annotations

import argparse
import datetime as dt
import json
import re
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
if str(HERE) not in sys.path:
    sys.path.insert(0, str(HERE))

import lab_runner  # noqa: E402
import lab_submit  # noqa: E402
import nine_voice_lab  # noqa: E402

LABEL_TO_KEY = {
    "claim": "claim",
    "evidence": "evidence",
    "requested_instrument": "requested_instrument",
    "aitb preset (optional)": "preset",
    "preset": "preset",
    "test_design (optional)": "test_design",
    "test_design": "test_design",
    "domain_hints (optional)": "domain_hints",
    "domain_hints": "domain_hints",
}


def parse_issue_body(body: str) -> dict:
    """Parse the markdown produced by .github/ISSUE_TEMPLATE/lab-request.yml."""
    if not isinstance(body, str) or not body.strip():
        return {}
    parts = re.split(r"(?m)^###[ \t]+([^\r\n]+?)[ \t]*\r?$", body)
    out = {}
    for i in range(1, len(parts) - 1, 2):
        label = parts[i].strip().lower()
        text = parts[i + 1].strip()
        key = LABEL_TO_KEY.get(label)
        if key is None:
            continue
        if text.lower() in {"_no response_", "no response", "none"} or not text:
            continue
        if key == "evidence":
            out[key] = [line.strip() for line in text.splitlines() if line.strip()]
        elif key == "domain_hints":
            items = [x.strip() for x in re.split(r"[,\n]+", text) if x.strip()]
            out[key] = items[:10]
        else:
            out[key] = text
    return out


def build_request(body: str, issue_number: int, *, today: dt.date | None = None) -> dict:
    req = parse_issue_body(body)
    if isinstance(req.get("requested_instrument"), str):
        req["requested_instrument"] = req["requested_instrument"].strip().upper()
    if isinstance(req.get("preset"), str):
        req["preset"] = req["preset"].strip()
    day = (today or dt.datetime.now(dt.timezone.utc).date()).strftime("%Y%m%d")
    req["request_id"] = "REQ-%s-%04d" % (day, int(issue_number) % 10000)
    errs = lab_submit.validate(req)
    if errs:
        raise ValueError("; ".join(errs))
    req["source_issue"] = int(issue_number)
    return req


def _summarize(req: dict, response: dict) -> dict:
    if response.get("instrument") == "AITB":
        return {
            "instrument": "AITB",
            "preset": response.get("preset"),
            "exit_code": response.get("exit_code"),
            "counts": response.get("counts"),
            "negative_control_items": response.get("negative_control_items"),
        }
    return {
        "instrument": response.get("instrument", "ORB"),
        "outcome": response.get("outcome"),
        "probe_kind": response.get("probe_kind"),
    }


def format_comment(req: dict, response: dict, run_url: str | None = None, route: dict | None = None) -> str:
    s = _summarize(req, response)
    lines = [
        "## LGD Lab auto response",
        "",
        "- request: `%s`" % req.get("request_id"),
        "- instrument: `%s`" % req.get("requested_instrument"),
        "- result: `%s`" % json.dumps(s, ensure_ascii=False, sort_keys=True),
        "",
        "This is a prototype auto-run of an allowlisted instrument only. It is not a verdict, "
        "certification, independent review, or an authorisation. The full response JSON is in the "
        "workflow artifact.",
    ]
    if route is not None:
        lines.insert(4, "- routed seats: `%s`" % ", ".join(x.get("id", "") for x in route.get("seats", [])))
        lines.insert(5, "- lex gate: `%s`" % ("BLOCK" if route.get("lex_gate", {}).get("blocked") else "pass"))
    if run_url:
        lines += ["", "Workflow run: %s" % run_url]
    return "\n".join(lines) + "\n"


def process_issue(body: str, issue_number: int, out_dir: Path, *, today: dt.date | None = None,
                  run_url: str | None = None) -> tuple[int, dict]:
    """Write response + comment; return (exit_code, auto-result dict)."""
    out = Path(out_dir).resolve()
    out.mkdir(parents=True, exist_ok=True)
    try:
        req = build_request(body, issue_number, today=today)
        route = nine_voice_lab.route(req)
        (out / "route.json").write_text(
            json.dumps(route, ensure_ascii=False, indent=2) + "\n", encoding="utf-8", newline="\n")
        (out / "route.md").write_text(nine_voice_lab.render_md(route), encoding="utf-8", newline="\n")
        if route.get("lex_gate", {}).get("blocked"):
            raise ValueError("nine-voice lex gate blocked this request wording: "
                             + ", ".join(route["lex_gate"].get("hits", [])))
        p = lab_runner.run_request(req, responses=out, orb_out=out, sandbox=True)
        response = json.loads(Path(p).read_text(encoding="utf-8"))
        comment = format_comment(req, response, run_url, route=route)
        doc = {"status": "answered", "request_id": req["request_id"],
               "instrument": req.get("requested_instrument"), "response_file": Path(p).name,
               "summary": _summarize(req, response),
               "routed_seats": [x.get("id") for x in route.get("seats", [])],
               "lex_blocked": bool(route.get("lex_gate", {}).get("blocked"))}
        code = 0
    except Exception as exc:  # keep an audit-able comment for validation/run failures
        comment = (
            "## LGD Lab auto response\n\n"
            "The automated run did not produce a result: %s: %s\n\n"
            "This is not an ALLOW, REFUSE or PASS. It is a failed/invalid request or run; "
            "nothing here is a verdict or certification.\n"
            % (type(exc).__name__, str(exc)[:1000])
        )
        doc = {"status": "error", "error_type": type(exc).__name__, "error": str(exc)[:1000]}
        code = 1
    (out / "comment.md").write_text(comment, encoding="utf-8", newline="\n")
    (out / "lab-auto-result.json").write_text(
        json.dumps(doc, ensure_ascii=False, indent=2) + "\n", encoding="utf-8", newline="\n"
    )
    return code, doc


def main(argv=None) -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--issue-body-file", required=True)
    ap.add_argument("--issue-number", type=int, required=True)
    ap.add_argument("--out-dir", required=True)
    ap.add_argument("--run-url", default=None)
    a = ap.parse_args(argv)
    body = Path(a.issue_body_file).read_text(encoding="utf-8")
    code, doc = process_issue(body, a.issue_number, Path(a.out_dir), run_url=a.run_url)
    print(json.dumps(doc, ensure_ascii=False))
    return code


if __name__ == "__main__":
    raise SystemExit(main())
