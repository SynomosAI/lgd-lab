/* LGD Lab public preview — small, dependency-free interactions. */
(function () {
  "use strict";

  var gateLabels = {
    receipt_integrity: "证据完整性",
    scope_match: "scope 匹配",
    evidence_level: "证据等级",
    independence: "独立性",
    freshness: "时效"
  };
  var outcomeTitles = {
    ALLOW: "可依赖，但只在这组 requirement 下",
    "NOT EVALUABLE": "证据不够，不能判过",
    STALE: "过期了：不是 FAIL，也不是 ALLOW",
    REFUSE: "完整性失败：拒绝"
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
      pill.className = "outcome-pill outcome-" + result.outcome;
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
          ? "显示全部 " + cards.length + " 份报告"
          : "显示 " + shown + " / " + cards.length + " 份报告";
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
        var original = "复制";
        function done(label) {
          btn.textContent = label;
          window.setTimeout(function () { btn.textContent = original; }, 2200);
        }
        if (navigator.clipboard && navigator.clipboard.writeText) {
          navigator.clipboard.writeText(text).then(function () { done("已复制 ✓"); }, function () {
            window.prompt("复制这段命令：", text);
          });
        } else {
          window.prompt("复制这段命令：", text);
        }
      });
    });
  }

  function init() {
    initExplorer();
    initReports();
    initCopyButtons();
  }

  if (document.readyState === "loading") {
    document.addEventListener("DOMContentLoaded", init);
  } else {
    init();
  }
})();
