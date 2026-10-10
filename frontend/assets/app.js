/* DataCard Auditor frontend — shared app module.
   Navigation state, mock-mode banner, local store, formatting helpers.
   No dependencies. No secrets: nothing here reads credential variables. */

(function () {
  "use strict";

  var NAV = [
    ["index.html", "Dashboard"],
    ["new-audit.html", "New audit"],
    ["extraction.html", "LLM extract"],
    ["progress.html", "Runs"],
    ["results.html", "Results"],
    ["reports.html", "Reports"],
    ["history.html", "History"],
    ["settings.html", "Settings & about"]
  ];

  function currentPage() {
    var p = window.location.pathname.split("/").pop() || "index.html";
    return p.split("?")[0].split("#")[0] || "index.html";
  }

  function renderNav() {
    var nav = document.getElementById("main-nav");
    if (!nav) return;
    var here = currentPage();
    NAV.forEach(function (item) {
      var a = document.createElement("a");
      a.href = item[0];
      a.textContent = item[1];
      if (item[0] === here) a.setAttribute("aria-current", "page");
      nav.appendChild(a);
    });
  }

  function isMockMode() {
    try {
      var q = new URLSearchParams(window.location.search);
      if (q.get("api") === "real") { window.localStorage.setItem("dca-api-mode", "real"); }
      if (q.get("api") === "mock") { window.localStorage.setItem("dca-api-mode", "mock"); }
      return (window.localStorage.getItem("dca-api-mode") || "mock") === "mock";
    } catch (e) {
      return true;
    }
  }

  function renderMockBanner() {
    var el = document.getElementById("mock-banner");
    if (!el) return;
    if (!isMockMode()) {
      el.hidden = true;
      return;
    }
    el.hidden = false;
  }

  var store = {
    read: function (key, fallback) {
      try {
        var raw = window.localStorage.getItem(key);
        return raw === null ? fallback : JSON.parse(raw);
      } catch (e) {
        return fallback;
      }
    },
    write: function (key, value) {
      try {
        window.localStorage.setItem(key, JSON.stringify(value));
      } catch (e) { /* storage full or unavailable: mock runs simply won't persist */ }
    }
  };

  function esc(text) {
    return String(text == null ? "" : text)
      .replace(/&/g, "&amp;").replace(/</g, "&lt;")
      .replace(/>/g, "&gt;").replace(/"/g, "&quot;");
  }

  function verdictBadge(verdict) {
    var map = {
      CONFIRMED: ["ok", "Supported"],
      CONTRADICTED: ["bad", "Conflicting"],
      AMBIGUOUS: ["warn", "Inconclusive"],
      CANNOT_VERIFY: ["neutral", "Cannot verify"]
    };
    var entry = map[verdict] || ["neutral", verdict || "Unknown"];
    return '<span class="badge ' + entry[0] + '">' + esc(entry[1]) + "</span>";
  }

  function runStatusBadge(status) {
    var map = {
      completed: ["ok", "Completed"],
      running: ["info", "Running"],
      queued: ["neutral", "Queued"],
      failed: ["bad", "Failed"]
    };
    var entry = map[status] || ["neutral", status || "Unknown"];
    return '<span class="badge ' + entry[0] + '">' + esc(entry[1]) + "</span>";
  }

  function fmtDate(iso) {
    try {
      return new Date(iso).toLocaleString();
    } catch (e) {
      return iso;
    }
  }

  function mockBadge() {
    return '<span class="badge mock">Mock data</span>';
  }

  window.DCA = {
    renderNav: renderNav,
    renderMockBanner: renderMockBanner,
    isMockMode: isMockMode,
    store: store,
    esc: esc,
    verdictBadge: verdictBadge,
    runStatusBadge: runStatusBadge,
    fmtDate: fmtDate,
    mockBadge: mockBadge,
    currentPage: currentPage
  };

  document.addEventListener("DOMContentLoaded", function () {
    renderNav();
    renderMockBanner();
  });
})();
