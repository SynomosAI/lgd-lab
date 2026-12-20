"""Tests for the simplest LGD Lab entry points: CLI, MCP, browser-verifier parity."""
from __future__ import annotations

import io
import json
import shutil
import subprocess
import sys
from contextlib import redirect_stdout
from pathlib import Path

import pytest

HERE = Path(__file__).resolve().parent
ROOT = HERE.parent
if str(HERE) not in sys.path:
    sys.path.insert(0, str(HERE))

import cli  # noqa: E402
import mcp_server  # noqa: E402


def _load(path: Path) -> dict:
    return json.loads(path.read_text(encoding="utf-8"))


def _demo_requirement() -> dict:
    return _load(HERE / "demo-requirement.json")


def test_cli_demo_runs_and_returns_allow() -> None:
    out = io.StringIO()
    with redirect_stdout(out):
        assert cli.main(["demo"]) == 0
    text = out.getvalue()
    assert "Outcome: ALLOW" in text
    assert "Receipt: LAB-20261219-0001" in text
    assert "Prototype only" in text


def test_cli_explain_lists_four_outcomes_and_order() -> None:
    out = io.StringIO()
    with redirect_stdout(out):
        assert cli.main(["explain"]) == 0
    text = out.getvalue()
    assert "ALLOW | REFUSE | NOT EVALUABLE | STALE" in text
    assert "REFUSE > NOT EVALUABLE > STALE > ALLOW" in text
    assert "first non-PASS" in text


def test_cli_check_reads_user_requirement_and_returns_stale(tmp_path: Path) -> None:
    requirement = _demo_requirement()
    requirement["as_of"] = "2027-01-02"
    req = tmp_path / "requirement.json"
    req.write_text(json.dumps(requirement), encoding="utf-8")
    out = io.StringIO()
    with redirect_stdout(out):
        code = cli.main(["check", str(HERE / "receipts" / "LAB-20261219-0001.json"),
                         "--requirement", str(req)])
    assert code == 0
    assert "Outcome: STALE" in out.getvalue()
    assert "First blocking gate: freshness" in out.getvalue()


def test_cli_check_rejects_invalid_json_with_exit_2(tmp_path: Path) -> None:
    bad = tmp_path / "bad.json"
    bad.write_text("{not json", encoding="utf-8")
    err = io.StringIO()
    import contextlib
    with contextlib.redirect_stderr(err):
        assert cli.main(["check", str(bad), "--requirement", str(tmp_path / "missing.json")]) == 2
    assert "not valid JSON" in err.getvalue()


def test_mcp_initialize_and_tool_discovery() -> None:
    init = mcp_server.handle({"jsonrpc": "2.0", "id": 1, "method": "initialize",
                              "params": {"protocolVersion": "2025-06-18"}})
    assert init["result"]["protocolVersion"] == "2025-06-18"
    assert init["result"]["serverInfo"]["name"] == "lgd-lab"
    listed = mcp_server.handle({"jsonrpc": "2.0", "id": 2, "method": "tools/list"})
    names = [tool["name"] for tool in listed["result"]["tools"]]
    assert names == ["lgd_lab_explain", "lgd_lab_check_receipt", "lgd_lab_make_request"]


def test_mcp_check_receipt_matches_python_and_refuses_tamper() -> None:
    receipt = _load(HERE / "receipts" / "LAB-20261219-0001.json")
    requirement = _demo_requirement()
    answer = mcp_server.handle({"jsonrpc": "2.0", "id": 1, "method": "tools/call",
                                 "params": {"name": "lgd_lab_check_receipt",
                                            "arguments": {"receipt": receipt, "requirement": requirement}}})
    assert answer["result"]["isError"] is False
    assert answer["result"]["structuredContent"]["outcome"] == "ALLOW"
    tampered = dict(receipt)
    tampered["claim"] = "edited after signing"
    answer = mcp_server.handle({"jsonrpc": "2.0", "id": 2, "method": "tools/call",
                                 "params": {"name": "lgd_lab_check_receipt",
                                            "arguments": {"receipt": tampered, "requirement": requirement}}})
    assert answer["result"]["structuredContent"]["outcome"] == "REFUSE"


def test_mcp_make_request_validates_and_never_submits() -> None:
    good = mcp_server.handle({"jsonrpc": "2.0", "id": 1, "method": "tools/call",
                               "params": {"name": "lgd_lab_make_request", "arguments": {
                                   "claim": "A public claim with at least twenty characters",
                                   "evidence": ["https://example.invalid/evidence"],
                                   "requested_instrument": "ORB"}}})
    body = good["result"]["structuredContent"]
    assert body["submitted"] is False
    assert body["validation_errors"] == []
    bad = mcp_server.handle({"jsonrpc": "2.0", "id": 2, "method": "tools/call",
                              "params": {"name": "lgd_lab_make_request", "arguments": {
                                  "claim": "short", "evidence": [], "requested_instrument": "ORB"}}})
    assert bad["result"]["isError"] is True


def test_mcp_stdio_is_utf8_on_windows() -> None:
    messages = [
        {"jsonrpc": "2.0", "id": 1, "method": "tools/call",
         "params": {"name": "lgd_lab_explain", "arguments": {}}},
    ]
    payload = b"".join(json.dumps(m, ensure_ascii=False).encode("utf-8") + b"\n" for m in messages)
    proc = subprocess.run([sys.executable, str(HERE / "mcp_server.py")], input=payload,
                          capture_output=True, check=True)
    answer = json.loads(proc.stdout.decode("utf-8"))
    assert answer["result"]["isError"] is False
    assert answer["result"]["structuredContent"]["precedence"] == "REFUSE > NOT EVALUABLE > STALE > ALLOW"


def test_site_samples_are_current_copies() -> None:
    assert _load(ROOT / "site" / "sample-receipt.json") == _load(HERE / "receipts" / "LAB-20261219-0001.json")
    assert _load(ROOT / "site" / "demo-requirement.json") == _demo_requirement()
    assert _load(ROOT / "site" / "signers.json") == _load(HERE / "signers.json")


def test_dsh_bundle_is_a_config_only_mcp_bundle() -> None:
    import yaml
    package = _load(ROOT / "dsh-plugin" / "package.json")
    assert package["dsh"]["bundle"]["patch"] == "./cordis.patch.yml"
    assert package["exports"]["./locale/*.json"] == "./locale/*.json"
    assert package["exports"]["./icon"] == "./icon.svg"
    patch = yaml.safe_load((ROOT / "dsh-plugin" / "cordis.patch.yml").read_text(encoding="utf-8"))
    row = patch[0]["insert"][0]
    assert row["id"] == "lgd-lab-mcp"
    assert row["name"] == "@deepseek-ai/dsh-mcp-client"
    assert row["config"]["serverName"] == "lgd_lab"
    assert row["config"]["transport"] == "stdio"
    assert row["config"]["args"][-1] == "lgd-lab-mcp"
    assert (ROOT / "dsh-plugin" / "locale" / "en.json").is_file()
    assert (ROOT / "dsh-plugin" / "locale" / "zh.json").is_file()
    assert (ROOT / "dsh-plugin" / "icon.svg").is_file()


def test_pyproject_exposes_cli_and_mcp_scripts() -> None:
    import tomllib
    project = tomllib.loads((ROOT / "pyproject.toml").read_text(encoding="utf-8"))["project"]
    assert project["scripts"]["lgd-lab"] == "lgd_lab.cli:main"
    assert project["scripts"]["lgd-lab-mcp"] == "lgd_lab.mcp_server:main"


def test_browser_verifier_matches_python_scenarios() -> None:
    node = shutil.which("node")
    if not node:
        pytest.skip("node is not on PATH; browser verifier parity not checked here")
    data_text = (ROOT / "site" / "data.js").read_text(encoding="utf-8")
    data = json.loads(data_text.split("window.LGD_DATA = ", 1)[1].strip().rstrip(";"))
    with __import__("tempfile").TemporaryDirectory() as td:
        temp = Path(td)
        (temp / "data.json").write_text(json.dumps(data), encoding="utf-8")
        script = r"""
const fs = require("fs");
const V = require(process.argv[1]);
const data = JSON.parse(fs.readFileSync(process.argv[2], "utf8"));
const receipt = JSON.parse(fs.readFileSync(process.argv[3], "utf8"));
const signers = V.signerMap(JSON.parse(fs.readFileSync(process.argv[4], "utf8")));
(async () => {
  const out = [];
  for (const s of data.scenarios) {
    let input = receipt;
    if (s.key === "refuse") { input = JSON.parse(JSON.stringify(receipt)); input.claim = "tampered receipt claim"; }
    out.push(await V.evaluateClaim(input, s.requirement, signers));
  }
  const body = JSON.parse(JSON.stringify(receipt)); delete body.integrity;
  const digest = await V.sha256Hex(V.canonicalize(body));
  console.log(JSON.stringify({results: out, digest}));
})();
"""
        proc = subprocess.run([node, "-e", script, str(ROOT / "site" / "verify.js"),
                               str(temp / "data.json"), str(HERE / "receipts" / "LAB-20261219-0001.json"),
                               str(HERE / "signers.json")], capture_output=True, text=True,
                              encoding="utf-8", check=True)
    got = json.loads(proc.stdout)
    for scenario, js_result in zip(data["scenarios"], got["results"]):
        assert js_result == scenario["result"], scenario["key"]
    assert got["digest"] == _load(HERE / "receipts" / "LAB-20261219-0001.json")["integrity"]["payload_sha256"]
