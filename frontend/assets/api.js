/* DataCard Auditor frontend — service layer.
   Mock mode is the default and is always banner-labeled (see app.js).
   Real mode is a stub: NO HTTP API EXISTS in this repository (the backend is a
   Python CLI + library: `python -m datacard_auditor.llm.evaluate`). Every real-mode
   call therefore fails closed with a missing-endpoint error that names the capability
   the UI needs. Replace RealService with fetch() calls if such an API is ever added.

   Nothing here touches credentials. API keys stay server-side, always.
*/

(function () {
  "use strict";

  var MISSING_ENDPOINTS = [
    "POST /api/audits — submit an audit (dataset + documentation + config)",
    "GET /api/audits — list audit runs",
    "GET /api/audits/{id} — run status and progress",
    "GET /api/audits/{id}/results — scored claims",
    "GET /api/audits/{id}/claims/{claim_id} — one claim with evidence",
    "GET /api/reports — list generated reports",
    "GET /api/reports/{id}/download — download JSON/CSV report"
  ];

  function missingEndpoint(what) {
    var err = new Error(
      "Backend endpoint unavailable: " + what + ". " +
      "This repository ships no HTTP API (see MISSING_ENDPOINTS in assets/api.js). " +
      "Stay in mock mode for UI development."
    );
    err.code = "NO_BACKEND";
    return err;
  }

  function latency() {
    return new Promise(function (resolve) { setTimeout(resolve, 250); });
  }

  function uid(prefix) {
    return (prefix || "mock") + "-" + Date.now().toString(36) + "-" +
      Math.floor(Math.random() * 1e6).toString(36);
  }

  /* ---- Mock service: deterministic sample run + localStorage run history ---- */

  var RUNS_KEY = "dca-mock-runs";
  var SAMPLE_RUN_URL = "data/sample-run.json";

  function loadJson(url) {
    return fetch(url).then(function (r) {
      if (!r.ok) throw new Error("Could not load " + url + " (HTTP " + r.status + ")");
      return r.json();
    });
  }

  var MockService = {
    mode: "mock",
    missingEndpoints: MISSING_ENDPOINTS.slice(),

    listRuns: function () {
      return latency().then(function () {
        var runs = window.DCA.store.read(RUNS_KEY, []);
        return runs.slice().sort(function (a, b) {
          return (b.created_at || "").localeCompare(a.created_at || "");
        });
      });
    },

    getRun: function (id) {
      return this.listRuns().then(function (runs) {
        var found = null;
        runs.forEach(function (r) { if (r.id === id) found = r; });
        if (!found) {
          var err = new Error("Mock run not found: " + id);
          err.code = "NOT_FOUND";
          throw err;
        }
        return found;
      });
    },

    // Starts a simulated run. NOT a real audit: claims are produced from the
    // bundled sample run so the UI workflow is exercisable end to end.
    startRun: function (spec) {
      if (!spec || !spec.dataset) {
        return Promise.reject(Object.assign(new Error("A dataset is required."), { code: "VALIDATION" }));
      }
      if (!spec.documentation || !spec.documentation.text) {
        return Promise.reject(Object.assign(new Error("Documentation text is required."), { code: "VALIDATION" }));
      }
      return loadJson(SAMPLE_RUN_URL).then(function (sample) {
        var run = {
          id: uid("run"),
          dataset: spec.dataset,
          config: spec.config || {},
          status: "queued",
          progress: null,
          created_at: new Date().toISOString(),
          finished_at: null,
          mock: true,
          summary: sample.summary,
          claims: sample.claims,
          failures: []
        };
        var runs = window.DCA.store.read(RUNS_KEY, []);
        runs.push(run);
        window.DCA.store.write(RUNS_KEY, runs);
        return run;
      });
    },

    // Advances one queued/running mock run by one step. Returns the updated run.
    // Simulated progress is labeled as such in the UI; see progress.html.
    advanceRun: function (id) {
      return this.getRun(id).then(function (run) {
        if (run.status === "queued") {
          run.status = "running";
          run.progress = { step: "extracting", detail: "Simulated: reading documentation." };
        } else if (run.status === "running" && run.progress && run.progress.step === "extracting") {
          run.progress = { step: "scoring", detail: "Simulated: matching extracted claims." };
        } else if (run.status === "running") {
          run.status = "completed";
          run.progress = null;
          run.finished_at = new Date().toISOString();
        }
        var runs = window.DCA.store.read(RUNS_KEY, []);
        var kept = false;
        runs.forEach(function (r, i) { if (r.id === id) { runs[i] = run; kept = true; } });
        if (kept) window.DCA.store.write(RUNS_KEY, runs);
        return run;
      });
    },

    deleteRun: function (id) {
      return latency().then(function () {
        var runs = window.DCA.store.read(RUNS_KEY, []);
        window.DCA.store.write(RUNS_KEY, runs.filter(function (r) { return r.id !== id; }));
        return true;
      });
    },

    // Mock report "generation": serialises the stored run. The formats (JSON, CSV)
    // mirror write_report's extraction-results.json/.csv contract.
    buildReport: function (id, format) {
      if (format !== "json" && format !== "csv") {
        return Promise.reject(Object.assign(
          new Error("Unsupported report format: " + format + ". Supported: json, csv."),
          { code: "VALIDATION" }));
      }
      return this.getRun(id).then(function (run) {
        if (run.status !== "completed") {
          var err = new Error("Report unavailable: mock run is " + run.status + ", not completed.");
          err.code = "NOT_READY";
          throw err;
        }
        return { run: run, format: format, mock: true, generated_at: new Date().toISOString() };
      });
    }
  };

  /* ---- Real service stub: fails closed until an HTTP API exists ---- */

  var RealService = {
    mode: "real",
    missingEndpoints: MISSING_ENDPOINTS.slice(),
    baseUrl: (function () {
      try {
        var q = new URLSearchParams(window.location.search);
        return q.get("apiBase") || window.localStorage.getItem("dca-api-base") || "";
      } catch (e) {
        return "";
      }
    })(),
    _unavailable: function (what) { return Promise.reject(missingEndpoint(what)); },
    listRuns: function () { return this._unavailable("GET /api/audits"); },
    getRun: function () { return this._unavailable("GET /api/audits/{id}"); },
    startRun: function () { return this._unavailable("POST /api/audits"); },
    advanceRun: function () { return this._unavailable("GET /api/audits/{id}"); },
    deleteRun: function () { return this._unavailable("DELETE /api/audits/{id}"); },
    buildReport: function () { return this._unavailable("GET /api/reports/{id}/download"); }
  };

  window.DCA_API = {
    MISSING_ENDPOINTS: MISSING_ENDPOINTS,
    forMode: function (mode) { return mode === "real" ? RealService : MockService; },
    current: function () {
      return (window.DCA && window.DCA.isMockMode()) ? MockService : RealService;
    }
  };
})();
