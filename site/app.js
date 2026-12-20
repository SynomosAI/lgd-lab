/* LGD Lab public preview — small, dependency-free interactions. */
(function () {
  "use strict";

  var gateLabels = {
    receipt_integrity: "Receipt integrity",
    scope_match: "Scope match",
    evidence_level: "Evidence level",
    independence: "Independence",
    freshness: "Freshness"
  };
  var outcomeTitles = {
    ALLOW: "Reliance is allowed — only for this requirement",
    "NOT EVALUABLE": "Not enough evidence: cannot pass",
    STALE: "Expired: not FAIL, not ALLOW",
    REFUSE: "Integrity failure: refused"
  };

  function el(id) { return document.getElementById(id); }

  function addChip(parent, text) {
    var span = document.createElement("span");
    span.textContent = text;
    parent.appendChild(span);
  }

  function initExplorer() {
    var data = window.LGD_DATA;
    var tabs = Array.prototype.slice.call(document.querySelectorAll('[role="tab"][data-scenario]'));
    var panel = el("outcome-panel");
    if (!data || !Array.isArray(data.scenarios) || !tabs.length || !panel) return;
    var active = 0;

    function selectTab(index, shouldFocus) {
      active = index;
      tabs.forEach(function (tab, i) {
        var selected = i === index;
        tab.setAttribute("aria-selected", selected ? "true" : "false");
        tab.tabIndex = selected ? 0 : -1;
        if (selected && shouldFocus) tab.focus();
      });
      render(index);
    }

    function render(index) {
      var scenario = data.scenarios[index];
      if (!scenario) return;
      var result = scenario.result;
      var pill = el("outcome-pill");
      pill.textContent = result.outcome;
      pill.className = "outcome-pill outcome-" + result.outcome.replace(/\s+/g, "_");
      el("outcome-title").textContent = outcomeTitles[result.outcome] || scenario.label;
      el("outcome-claim").textContent = result.claim || scenario.label;

      var chips = el("req-chips");
      chips.textContent = "";
      var req = scenario.requirement || {};
      addChip(chips, "required_evidence_level: " + (req.required_evidence_level || "E0"));
      addChip(chips, "require_independent: " + (req.require_independent ? "true" : "false"));
      addChip(chips, "as_of: " + (req.as_of || "?"));
      addChip(chips, "valid_until: " + (req.valid_until || "?"));
      if (req.scope) addChip(chips, "scope: " + JSON.stringify(req.scope));

      var list = el("gate-list");
      list.textContent = "";
      result.gates.forEach(function (gate, i) {
        var item = document.createElement("li");
        item.className = "gate";
        if (gate.name === result.first_blocking_gate) item.classList.add("is-blocked");
        if (gate.status === "FAIL") item.classList.add("is-fail");

        var indexSpan = document.createElement("span");
        indexSpan.className = "gate-index";
        indexSpan.textContent = "0" + (i + 1);

        var body = document.createElement("span");
        var name = document.createElement("span");
        name.className = "gate-name";
        name.textContent = gateLabels[gate.name] || gate.name;
        var detail = document.createElement("span");
        detail.className = "gate-detail";
        detail.textContent = gate.detail;
        body.appendChild(name);
        body.appendChild(detail);

        var status = document.createElement("span");
        status.className = "gate-status " + gate.status;
        status.textContent = gate.status;

        item.appendChild(indexSpan);
        item.appendChild(body);
        item.appendChild(status);
        list.appendChild(item);
      });

      el("next-action").textContent = result.next_action || "";
      panel.setAttribute("aria-labelledby", tabs[index].id);
    }

    tabs.forEach(function (tab, i) {
      tab.addEventListener("click", function () { selectTab(i, false); });
      tab.addEventListener("keydown", function (event) {
        var next = null;
        if (event.key === "ArrowDown" || event.key === "ArrowRight") next = (active + 1) % tabs.length;
        if (event.key === "ArrowUp" || event.key === "ArrowLeft") next = (active - 1 + tabs.length) % tabs.length;
        if (event.key === "Home") next = 0;
        if (event.key === "End") next = tabs.length - 1;
        if (next !== null) {
          event.preventDefault();
          selectTab(next, true);
        }
      });
    });

    selectTab(0, false);
  }

  function initReports() {
    var cards = Array.prototype.slice.call(document.querySelectorAll(".report-card"));
    var filters = Array.prototype.slice.call(document.querySelectorAll(".filter"));
    var input = el("report-search");
    var count = el("result-count");
    var empty = el("report-empty");
    if (!cards.length || !filters.length) return;
    var activeFilter = "all";
    var query = "";

    function apply() {
      var shown = 0;
      var needle = query.trim().toLowerCase();
      cards.forEach(function (card) {
        var okCat = activeFilter === "all" || card.getAttribute("data-cat") === activeFilter;
        var okText = !needle || card.textContent.toLowerCase().indexOf(needle) !== -1;
        var visible = okCat && okText;
        card.hidden = !visible;
        if (visible) shown++;
      });
      if (count) {
        count.textContent = shown === cards.length
          ? "Showing all " + cards.length + " reports"
          : "Showing " + shown + " / " + cards.length + " reports";
      }
      if (empty) empty.hidden = shown !== 0;
    }

    filters.forEach(function (btn) {
      btn.addEventListener("click", function () {
        activeFilter = btn.getAttribute("data-filter") || "all";
        filters.forEach(function (b) { b.setAttribute("aria-pressed", b === btn ? "true" : "false"); });
        apply();
      });
    });
    if (input) {
      input.addEventListener("input", function () {
        query = input.value || "";
        apply();
      });
    }
    apply();
  }

  function initCopyButtons() {
    var buttons = Array.prototype.slice.call(document.querySelectorAll("[data-copy-target]"));
    buttons.forEach(function (btn) {
      btn.addEventListener("click", function () {
        var target = el(btn.getAttribute("data-copy-target"));
        if (!target) return;
        var text = target.textContent.replace(/\n+$/, "");
        var original = "Copy";
        function done(label) {
          btn.textContent = label;
          window.setTimeout(function () { btn.textContent = original; }, 2200);
        }
        if (navigator.clipboard && navigator.clipboard.writeText) {
          navigator.clipboard.writeText(text).then(function () { done("Copied ✓"); }, function () {
            window.prompt("Copy this command:", text);
          });
        } else {
          window.prompt("Copy this command:", text);
        }
      });
    });
  }

  function initVerifier() {
    var V = window.LGDVerify;
    var receiptEl = el("verify-receipt");
    var requirementEl = el("verify-requirement");
    var runBtn = el("verify-run");
    var resultEl = el("verify-result");
    var messageEl = el("verify-message");
    var emptyEl = el("verify-empty");
    var statusEl = el("verify-status");
    if (!V || !receiptEl || !requirementEl || !runBtn || !resultEl) return;

    var signers = null;
    var sampleReceipt = null;
    var sampleRequirement = null;
    var lastResult = null;

    function clone(value) { return JSON.parse(JSON.stringify(value)); }
    function pretty(value) { return JSON.stringify(value, null, 2); }
    function setStatus(text) { if (statusEl) statusEl.textContent = text; }
    function hideMessage() { messageEl.hidden = true; messageEl.textContent = ""; }
    function showMessage(text) {
      messageEl.textContent = text;
      messageEl.hidden = false;
      resultEl.hidden = true;
      if (emptyEl) emptyEl.hidden = true;
    }

    function addChip(parent, text) {
      var span = document.createElement("span");
      span.textContent = text;
      parent.appendChild(span);
    }

    function summaryText(result) {
      var lines = [
        "LGD Lab — check outcome (prototype)",
        "Receipt: " + (result.receipt_id || "unknown"),
        "Claim: " + (result.claim || ""),
        "Outcome: " + result.outcome,
        "First blocking gate: " + (result.first_blocking_gate || "none"),
        ""
      ];
      result.gates.forEach(function (gate, i) {
        lines.push((i + 1) + ". " + gate.status + " — " + gate.name + ": " + gate.detail);
      });
      lines.push("", "Next: " + result.next_action);
      lines.push("", "Prototype only. A check outcome is not an authorisation, a release decision, a certification or an independent third-party review.");
      return lines.join("\n");
    }

    function renderResult(result, requirement) {
      var pill = el("verify-outcome");
      pill.textContent = result.outcome;
      pill.className = "outcome-pill outcome-" + result.outcome.replace(/\s+/g, "_");
      el("verify-result-title").textContent = outcomeTitles[result.outcome] || result.outcome;
      el("verify-claim").textContent = (result.receipt_id ? "receipt " + result.receipt_id + " · " : "") +
        (result.claim || "(no claim text in requirement)");

      var chips = el("verify-chips");
      chips.textContent = "";
      addChip(chips, "required_evidence_level: " + (requirement.required_evidence_level || "E0"));
      addChip(chips, "require_independent: " + (requirement.require_independent ? "true" : "false"));
      addChip(chips, "as_of: " + (requirement.as_of || "?"));
      addChip(chips, "valid_until: " + (requirement.valid_until || "?"));
      if (requirement.scope) addChip(chips, "scope: " + JSON.stringify(requirement.scope));

      var list = el("verify-gates");
      list.textContent = "";
      result.gates.forEach(function (gate, i) {
        var item = document.createElement("li");
        item.className = "gate";
        if (gate.name === result.first_blocking_gate) item.classList.add("is-blocked");
        if (gate.status === "FAIL") item.classList.add("is-fail");

        var indexSpan = document.createElement("span");
        indexSpan.className = "gate-index";
        indexSpan.textContent = "0" + (i + 1);

        var body = document.createElement("span");
        var name = document.createElement("span");
        name.className = "gate-name";
        name.textContent = gateLabels[gate.name] || gate.name;
        var detail = document.createElement("span");
        detail.className = "gate-detail";
        detail.textContent = gate.detail;
        body.appendChild(name);
        body.appendChild(detail);

        var status = document.createElement("span");
        status.className = "gate-status " + gate.status;
        status.textContent = gate.status;

        item.appendChild(indexSpan);
        item.appendChild(body);
        item.appendChild(status);
        list.appendChild(item);
      });

      el("verify-next").textContent = result.next_action || "";
      resultEl.hidden = false;
      if (emptyEl) emptyEl.hidden = true;
      hideMessage();
    }

    async function runCheck() {
      hideMessage();
      setStatus("Checking in your browser…");
      var receipt;
      var requirement;
      try {
        receipt = JSON.parse(receiptEl.value);
        requirement = JSON.parse(requirementEl.value);
      } catch (err) {
        setStatus("Not checked");
        showMessage("Could not parse the JSON: " + err.message);
        return;
      }
      if (!signers) {
        setStatus("Signer data still loading…");
        showMessage("The public sample signer registry is still loading. Try again in a moment.");
        return;
      }
      try {
        var result = await V.evaluateClaim(receipt, requirement, V.signerMap(signers));
        lastResult = result;
        renderResult(result, requirement);
        setStatus("Checked locally. Nothing was uploaded.");
      } catch (err) {
        setStatus("Not checked");
        showMessage("Local verification could not run: " + err.message);
      }
    }

    function setInputs(receipt, requirement) {
      receiptEl.value = pretty(receipt);
      requirementEl.value = pretty(requirement);
    }

    function preset(name) {
      var receipt = clone(sampleReceipt);
      var requirement = clone(sampleRequirement);
      if (name === "not-evaluable") {
        requirement.required_evidence_level = "E3";
        requirement.require_independent = true;
        requirement.claim_id = "EXPLORER-NE";
        requirement.claim = "LAB-20261219-0001 may be used as E3 independent evidence for this internal review";
      } else if (name === "stale") {
        requirement.as_of = "2027-01-02";
        requirement.claim_id = "EXPLORER-STALE";
        requirement.claim = "LAB-20261219-0001 may be used as E2 evidence after its declared validity window";
      } else if (name === "refuse") {
        receipt.claim = String(receipt.claim || "") + " (edited in browser)";
        requirement.claim_id = "EXPLORER-REFUSE";
        requirement.claim = "tampered receipt claim";
      } else {
        requirement.claim_id = "EXPLORER-ALLOW";
      }
      setInputs(receipt, requirement);
      return runCheck();
    }

    var presets = Array.prototype.slice.call(document.querySelectorAll("[data-verify-preset]"));
    presets.forEach(function (btn) {
      btn.addEventListener("click", function () {
        presets.forEach(function (b) { b.setAttribute("aria-pressed", b === btn ? "true" : "false"); });
        preset(btn.getAttribute("data-verify-preset") || "allow");
      });
    });
    runBtn.addEventListener("click", runCheck);
    var resetBtn = el("verify-reset");
    if (resetBtn) resetBtn.addEventListener("click", function () {
      presets.forEach(function (b) { b.setAttribute("aria-pressed", b.getAttribute("data-verify-preset") === "allow" ? "true" : "false"); });
      preset("allow");
    });

    var copyBtn = el("verify-copy");
    if (copyBtn) copyBtn.addEventListener("click", function () {
      if (!lastResult) return;
      var text = summaryText(lastResult);
      function done(label) {
        var old = "Copy summary";
        copyBtn.textContent = label;
        window.setTimeout(function () { copyBtn.textContent = old; }, 2200);
      }
      if (navigator.clipboard && navigator.clipboard.writeText) {
        navigator.clipboard.writeText(text).then(function () { done("Copied ✓"); }, function () { window.prompt("Copy this result:", text); });
      } else {
        window.prompt("Copy this result:", text);
      }
    });

    var downloadBtn = el("verify-download");
    if (downloadBtn) downloadBtn.addEventListener("click", function () {
      if (!lastResult) return;
      var blob = new Blob([pretty(lastResult) + "\n"], { type: "application/json" });
      var url = URL.createObjectURL(blob);
      var link = document.createElement("a");
      link.href = url;
      link.download = (lastResult.receipt_id || "lgd-lab") + "-claim-outcome.json";
      document.body.appendChild(link);
      link.click();
      link.remove();
      window.setTimeout(function () { URL.revokeObjectURL(url); }, 1000);
    });

    Promise.all([
      fetch("sample-receipt.json").then(function (r) { if (!r.ok) throw new Error("sample-receipt.json " + r.status); return r.json(); }),
      fetch("demo-requirement.json").then(function (r) { if (!r.ok) throw new Error("demo-requirement.json " + r.status); return r.json(); }),
      fetch("signers.json").then(function (r) { if (!r.ok) throw new Error("signers.json " + r.status); return r.json(); })
    ]).then(function (loaded) {
      sampleReceipt = loaded[0];
      sampleRequirement = loaded[1];
      signers = loaded[2];
      setInputs(sampleReceipt, sampleRequirement);
      var allowBtn = presets.filter(function (b) { return b.getAttribute("data-verify-preset") === "allow"; })[0];
      if (allowBtn) allowBtn.setAttribute("aria-pressed", "true");
      runCheck();
    }).catch(function (err) {
      setStatus("Sample data unavailable");
      showMessage("Could not load the local sample data: " + err.message + ". Serve this page over HTTPS or localhost.");
    });
  }

  function init() {
    initExplorer();
    initReports();
    initCopyButtons();
    initVerifier();
  }

  if (document.readyState === "loading") {
    document.addEventListener("DOMContentLoaded", init);
  } else {
    init();
  }
})();
