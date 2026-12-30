/* DataCard Auditor frontend — shared app module.
   Navigation state, mock-mode banner, local store, formatting helpers.
   No dependencies. No secrets: nothing here reads credential variables. */

(function () {
  "use strict";

  var NAV = [
    ["index.html", "Home"],
    ["demo.html", "Demo"],
    ["upload.html", "Audit a CSV"],
    ["new-audit.html", "Benchmark datasets"],
    ["history.html", "Saved audits"],
    ["settings.html", "Settings"]
  ];
  // Pages reached from another page light up that page's link.
  var PARENT = {
    "results.html": "history.html",
    "claim.html": "history.html",
    "progress.html": "history.html",
    "reports.html": "history.html",
    "extraction.html": "upload.html"
  };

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
      if (item[0] === "settings.html") a.className = "mode";
      if (item[0] === (PARENT[here] || here)) a.setAttribute("aria-current", "page");
      nav.appendChild(a);
    });
    // On a phone the links scroll sideways, so bring the current one into view.
    var on = nav.querySelector("[aria-current]");
    if (on) nav.scrollLeft = on.offsetLeft - nav.offsetLeft - 16;
  }

  // Set by `python -m datacard_auditor.web`, which serves the pages and the API together.
  function servedWithApi() {
    return !!document.querySelector('meta[name="dca-local-api"]');
  }

  function isMockMode() {
    if (servedWithApi()) return false;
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
      CONFIRMED: ["ok", "Confirmed"],
      CONTRADICTED: ["bad", "Contradicted"],
      AMBIGUOUS: ["warn", "Ambiguous"],
      CANNOT_VERIFY: ["neutral", "Cannot verify"]
    };
    var entry = map[verdict] || ["neutral", verdict || "Unknown"];
    return '<span class="badge verdict ' + entry[0] + '">' + esc(entry[1]) + "</span>";
  }

  // "rule_name: explanation | notes: ..." becomes a plain sentence. The full wording stays in
  // the downloaded reports.
  var PLAIN = {
    supported_exact_full_scan: "Every row was checked and the claim holds.",
    contradicted_exact: "The data conflicts with this claim.",
    inconclusive_ambiguous_interpretation: "The claim can be read in more than one way, so one check cannot settle it.",
    not_applicable_no_target: "The data has nothing to check this claim against."
  };
  function fmtReason(reason) {
    var rule = PLAIN[(/^([a-z_]+): /.exec(reason || "") || [])[1]];
    if (rule) {
      var seen = (/examples: \[([^\]]*)\]/.exec(reason) || [])[1];
      return rule + (seen ? " For example: " + seen.replace(/'/g, "") + "." : "");
    }
    var text = String(reason || "").replace(/^[a-z_]+: /, "").replace(/ \| notes: /, ". ")
      .replace(/examples: \[([^\]]*)\]/, "Examples: $1").replace(/'/g, "");
    return text.charAt(0).toUpperCase() + text.slice(1);
  }

  // The checkers record a count for some claims, so say what was counted.
  var FOUND = {
    column_schema_check: "columns found",
    row_count_check: "rows found",
    missing_values_check: "missing values found",
    duplicates_check: "duplicate rows found",
    date_range_check: "dates found"
  };
  function found(c) {
    var value = fmtObserved(c.observed_value);
    if (!value) return ["Found", "nothing"];
    if (c.checker === "value_range_check" && /^\d+$/.test(value)) {
      return [c.verdict === "CONTRADICTED" ? "Values outside" : "Distinct values", value];
    }
    var label = FOUND[c.checker] || "found";
    return [label.charAt(0).toUpperCase() + label.slice(1), value];
  }

  // Problems first: that is what a reader came for.
  var VERDICT_ORDER = ["CONTRADICTED", "AMBIGUOUS", "CANNOT_VERIFY", "CONFIRMED"];
  var MARK = { CONTRADICTED: "bad", AMBIGUOUS: "warn", CANNOT_VERIFY: "neutral", CONFIRMED: "ok" };

  // One bar split by verdict. The counts are always written next to it or in its label.
  function verdictBar(by) {
    var label = VERDICT_ORDER.filter(function (v) { return by[v]; }).map(function (v) {
      return by[v] + " " + v.toLowerCase().replace("_", " ");
    }).join(", ");
    return '<span class="vbar" role="img" aria-label="' + esc(label || "no claims checked") + '">' + VERDICT_ORDER.map(function (v) {
      return by[v] ? '<i class="' + MARK[v] + '" style="flex-grow:' + Number(by[v]) + '"></i>' : "";
    }).join("") + "</span>";
  }
  function byVerdict(claims) {
    return claims.map(function (c, i) { return { c: c, i: i }; }).sort(function (a, b) {
      return VERDICT_ORDER.indexOf(a.c.verdict) - VERDICT_ORDER.indexOf(b.c.verdict) || a.i - b.i;
    }).map(function (x) { return x.c; });
  }

  // Ranges and sets are recorded as 0..200 and {a, b}.
  function fmtExpected(value) {
    return String(value || "").replace(/^\{(.*)\}$/, "$1").replace(/^(\S+?)\.\.(\S+)$/, "$1 to $2") || "nothing specific";
  }

  // hrefFor is optional: it gives each quote a link to its own page.
  function claimList(claims, hrefFor) {
    return '<ul class="claims">' + byVerdict(claims).map(function (c) {
      var f = found(c);
      return '<li class="' + MARK[c.verdict] + '"><div>' + verdictBadge(c.verdict) + "</div><div>" +
        '<div class="quote">' + (hrefFor ? '<a href="' + esc(hrefFor(c)) + '">' + inline(c.quote) + "</a>" : inline(c.quote)) + "</div>" +
        '<p class="compare">' + esc(fmtReason(c.reason)) + "</p>" +
        (c.review_required ? '<p class="compare">A label from the model disagreed with the check, so look at this one yourself.</p>' : "") +
        (c.evidence ? "<details><summary>Evidence</summary><pre class='evidence'>" + esc(c.evidence) + (c.reason ? "\n\nDecision: " + esc(c.reason) : "") + "</pre></details>" : "") +
        '</div><dl class="sides"><dt>README says</dt><dd>' + esc(fmtExpected(c.expected_value)) + "</dd><dt>" +
        esc(f[0]) + "</dt><dd>" + esc(f[1]) + "</dd></dl></li>";
    }).join("") + "</ul>";
  }

  // Escaped text with `code` shown as code, the way a README shows it.
  function inline(text) {
    return esc(text || "").replace(/`([^`]+)`/g, "<code>$1</code>");
  }

  // The claims to fix, as plain text to paste into an issue or an email.
  function problemText(dataset, claims) {
    var bad = claims.filter(function (c) { return c.verdict === "CONTRADICTED"; });
    if (!bad.length) return "";
    return "Documentation claims that do not match the data in " + dataset + ":\n\n" + bad.map(function (c, i) {
      var f = found(c), more = (/examples: \[([^\]]*)\]/.exec(c.reason || "") || [])[1];
      return (i + 1) + ". \"" + c.quote + "\"\n   Documentation says: " + (c.expected_value || "nothing specific") +
        "\n   " + f[0] + ": " + f[1] + (more ? " (for example " + more.replace(/'/g, "") + ")" : "");
    }).join("\n\n") + "\n";
  }

  // Shows a copy button only when there is something to fix.
  function copyProblems(button, dataset, claims) {
    var text = problemText(dataset, claims);
    button.hidden = !text;
    button.onclick = function () {
      navigator.clipboard.writeText(text).then(function () {
        button.textContent = "Copied";
      }, function () {
        button.textContent = "Copying was blocked";
      }).then(function () {
        setTimeout(function () { button.textContent = "Copy problems"; }, 2000);
      });
    };
  }

  // Verdict counts that also filter. onPick receives "" for all.
  function verdictFilters(box, claims, onPick) {
    var picked = "";
    function draw() {
      box.innerHTML = verdictBar(claims.reduce(function (by, c) { by[c.verdict] = (by[c.verdict] || 0) + 1; return by; }, {}));
      [["", "All"]].concat(VERDICT_ORDER.map(function (v) { return [v, null]; })).forEach(function (f) {
        var n = f[0] ? claims.filter(function (c) { return c.verdict === f[0]; }).length : claims.length;
        if (f[0] && !n) return;
        var b = document.createElement("button");
        b.type = "button";
        b.innerHTML = (f[0] ? verdictBadge(f[0]) : "All") + " <b>" + n + "</b>";
        b.setAttribute("aria-pressed", String(picked === f[0]));
        b.addEventListener("click", function () { picked = f[0]; draw(); onPick(picked); });
        box.appendChild(b);
      });
    }
    draw();
    onPick(picked);
  }

  // Saved audits, newest first: the same table on the home page and in Saved audits.
  function openLink(r) {
    return (r.upload ? "upload.html?audit=" : r.status === "completed" ? "results.html?run=" : "progress.html?run=") + encodeURIComponent(r.id);
  }
  function auditTable(list) {
    return '<div class="table-scroll"><table class="data audits"><thead><tr><th scope="col">Dataset</th>' +
      '<th scope="col">Result</th><th scope="col">Source</th><th scope="col">Checked</th></tr></thead><tbody>' +
      list.map(function (r) {
        var by = (r.counts && r.counts.by_verdict) || (r.summary && r.summary.by_verdict) || {};
        var total = r.counts ? r.counts.checked : r.summary && r.summary.total;
        var result = r.status !== "completed" ? runStatusBadge(r.status === "extraction_failed" ? "failed" : r.status)
          : !total ? "No claim could be checked"
          : verdictBar(by) + "<span>" + esc(String(by.CONTRADICTED || 0)) + " of " + esc(String(total)) + " do not match</span>";
        return '<tr><td><a href="' + openLink(r) + '">' + esc(r.dataset || r.id) + "</a> " + dataBadge() + '</td><td class="result">' + result +
          "</td><td>" + (r.upload ? "Your CSV" : "Benchmark") + "</td><td>" + esc(fmtDate(r.created_at)) + "</td></tr>";
      }).join("") + "</tbody></table></div>";
  }

  function runStatusBadge(status) {
    var map = {
      completed: ["ok", "Completed"],
      running: ["neutral", "Running"],
      queued: ["neutral", "Queued"],
      failed: ["bad", "Failed"]
    };
    var entry = map[status] || ["neutral", status || "Unknown"];
    return '<span class="badge ' + entry[0] + '">' + esc(entry[1]) + "</span>";
  }

  function fmtDate(iso) {
    try {
      return new Date(iso).toLocaleString(undefined, { dateStyle: "medium", timeStyle: "short" });
    } catch (e) {
      return iso;
    }
  }

  // Checkers record lists and pairs in Python notation; show them as plain text.
  function fmtObserved(value) {
    var text = String(value == null ? "" : value);
    var inner = /^[(\[](.*)[)\]]$/.exec(text);
    if (!inner) return text;
    return inner[1].replace(/'([^']*)'/g, "$1").replace(/,\s*$/, "")
      .replace(/^([^,]+), ([^,]+)$/, text.charAt(0) === "(" ? "$1 to $2" : "$1, $2");
  }

  function mockBadge() {
    return '<span class="badge">Sample data</span>';
  }

  // Tags sample data only, so a real result is never marked as a sample.
  function dataBadge() {
    return isMockMode() ? mockBadge() : "";
  }

  // Static copy is written for mock mode. data-real holds the wording for real mode.
  function applyModeText() {
    if (isMockMode()) return;
    Array.prototype.forEach.call(document.querySelectorAll("[data-real]"), function (el) {
      el.textContent = el.getAttribute("data-real");
    });
  }

  window.DCA = {
    renderNav: renderNav,
    renderMockBanner: renderMockBanner,
    isMockMode: isMockMode,
    servedWithApi: servedWithApi,
    store: store,
    esc: esc,
    verdictBadge: verdictBadge,
    runStatusBadge: runStatusBadge,
    fmtDate: fmtDate,
    fmtObserved: fmtObserved,
    fmtReason: fmtReason,
    found: found,
    byVerdict: byVerdict,
    claimList: claimList,
    fmtExpected: fmtExpected,
    verdictBar: verdictBar,
    openLink: openLink,
    auditTable: auditTable,
    inline: inline,
    problemText: problemText,
    copyProblems: copyProblems,
    verdictFilters: verdictFilters,
    mockBadge: mockBadge,
    dataBadge: dataBadge,
    currentPage: currentPage
  };

  document.addEventListener("DOMContentLoaded", function () {
    renderNav();
    renderMockBanner();
    applyModeText();
  });
})();
