/* DataCard Auditor frontend — service layer.
   Mock mode is the default and is always banner-labeled (see app.js).
   Real mode calls the loopback deterministic audit API
   (`python -m datacard_auditor.api`, see docs/backend-http-api.md) and fails closed
   whenever the API is unreachable or an operation is unsupported: errors surface in
   the page's error state, never as mock data.

   Nothing here touches credentials. API keys stay server-side, always.
*/

(function () {
  "use strict";

  var MISSING_ENDPOINTS = [
    "Datasets must be CSV files of up to 500 KB, 50,000 rows and 500 columns.",
    "Excel, JSON and database files are not supported."
  ];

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

    listDatasets: function () {
      return loadJson("data/register.json").then(function (reg) { return reg.datasets; });
    },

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
          var err = new Error("Sample audit not found: " + id);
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
          run.progress = { step: "extracting", detail: "reading documentation" };
        } else if (run.status === "running" && run.progress && run.progress.step === "extracting") {
          run.progress = { step: "scoring", detail: "checking claims" };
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
          var err = new Error("Report unavailable: this sample audit is " + run.status + ", not completed.");
          err.code = "NOT_READY";
          throw err;
        }
        return { run: run, format: format, mock: true, generated_at: new Date().toISOString() };
      });
    }
  };

  /* ---- Real service: fetch() against the loopback API. Fails closed. ---- */

  var NO_KEY = "No model key is set, so the README cannot be read. Stop the program and start it with: " +
    "python -m datacard_auditor.web --ask-key";

  function apiError(prefix, status, body) {
    var detail = "";
    try {
      var parsed = JSON.parse(body);
      if (parsed && /^(credential|model)_not_configured$/.test(parsed.error)) {
        return Object.assign(new Error(NO_KEY), { code: "API_ERROR", status: status });
      }
      if (parsed && parsed.error) detail = ": " + parsed.error + " — " + (parsed.message || "");
    } catch (e) {
      if (body) detail = ": HTTP " + status;
    }
    var err = new Error(prefix + " failed (HTTP " + status + ")" + detail);
    err.code = status === 404 ? "NOT_FOUND" : "API_ERROR";
    err.status = status;
    return err;
  }

  function unreachable(base) {
    if (window.DCA.servedWithApi()) {
      return "DataCard Auditor has stopped. Start it again with: python -m datacard_auditor.web";
    }
    return "The local API is not answering at " + base + ". Start it with: python -m datacard_auditor.api. " +
      "Or switch to sample data in Settings.";
  }

  function toCsv(run) {
    var head = ["claim_id", "dataset", "claim_type", "verdict", "expected_value", "observed_value", "evidence"];
    function cell(v) {
      v = String(v == null ? "" : v);
      return /[",\n]/.test(v) ? '"' + v.replace(/"/g, '""') + '"' : v;
    }
    var lines = [head.join(",")];
    (run.claims || []).forEach(function (c) {
      var evidence = Array.isArray(c.evidence)
        ? c.evidence.map(function (e) { return e.quote || ""; }).join(" | ")
        : (c.evidence || "");
      lines.push(head.map(function (k) {
        return cell(k === "evidence" ? evidence : c[k]);
      }).join(","));
    });
    return lines.join("\n") + "\n";
  }

  // Real claim records carry evidence as an array of {source, retrieved_on, quote}.
  // Pages render a string, so normalise at the service boundary — never in pages.
  function normaliseClaim(c) {
    var out = {};
    Object.keys(c || {}).forEach(function (k) { out[k] = c[k]; });
    if (Array.isArray(out.evidence)) {
      out.evidence = out.evidence.map(function (e) {
        return (e.quote || "") + " [" + (e.source || "evidence") + "]";
      }).join("\n");
    }
    if (out.observed_value == null) out.observed_value = "";
    return out;
  }

  function normaliseRun(run) {
    run.claims = (run.claims || []).map(normaliseClaim);
    return run;
  }

  var RealService = {
    mode: "real",
    missingEndpoints: MISSING_ENDPOINTS.slice(),
    baseUrl: function () {
      if (window.DCA.servedWithApi()) return window.location.origin;
      try {
        var q = new URLSearchParams(window.location.search);
        return (q.get("apiBase") || window.localStorage.getItem("dca-api-base") || "").replace(/\/$/, "");
      } catch (e) {
        return "";
      }
    },
    _get: function (path) {
      var base = this.baseUrl();
      if (!base) {
        return Promise.reject(Object.assign(
          new Error("No API base URL configured. Set one in Settings, then switch to real mode."),
          { code: "NO_BACKEND" }));
      }
      return fetch(base + path).then(function (r) {
        if (!r.ok) {
          return r.text().then(function (t) { throw apiError("GET " + path, r.status, t); });
        }
        return r.json();
      }).catch(function (err) {
        if (err && (err.code === "NOT_FOUND" || err.code === "API_ERROR")) throw err;
        var net = new Error(unreachable(base));
        net.code = "NO_BACKEND";
        throw net;
      });
    },
    health: function () { return this._get("/api/health"); },
    startExtraction: function (spec) {
      var base = this.baseUrl();
      if (!base) {
        return Promise.reject(Object.assign(
          new Error("No API base URL configured. Set one in Settings, then switch to real mode."),
          { code: "NO_BACKEND" }));
      }
      var documentation = (spec && spec.documentation) || {};
      if (spec && spec.text != null && documentation.text == null) {
        documentation = { dataset: spec.dataset, text: spec.text };
      }
      return fetch(base + "/api/extractions", {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({
          documentation: {
            dataset: (spec && spec.dataset) || "",
            text: documentation.text || ""
          },
          model: (spec && spec.model) || "",
          max_attempts: (spec && spec.max_attempts) || 3
        })
      }).then(function (r) {
        if (!r.ok) {
          return r.text().then(function (t) { throw apiError("POST /api/extractions", r.status, t); });
        }
        return r.json();
      }).then(function (p) {
        var ex = p.extraction || {};
        return {
          claims: ex.claims || [],
          errors: ex.errors || [],
          attempts: ex.attempts || 0,
          model: ex.model || "",
          status: ex.status || "unknown",
          mock: false
        };
      }).catch(function (err) {
        if (err && (err.code === "NOT_FOUND" || err.code === "API_ERROR")) throw err;
        var net = new Error(unreachable(base));
        net.code = "NO_BACKEND";
        throw net;
      });
    },
    uploadAudit: function (spec) {
      var base = this.baseUrl();
      if (!base) {
        return Promise.reject(Object.assign(
          new Error("No API base URL configured. Set one in Settings, then switch to real mode."),
          { code: "NO_BACKEND" }));
      }
      spec = spec || {};
      return fetch(base + "/api/upload-audits", {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({
          dataset: spec.dataset || "",
          csv: spec.csvText || "",
          csv_filename: spec.csvFilename || "upload.csv",
          documentation: spec.documentation || "",
          documentation_filename: spec.documentationFilename || "",
          model: spec.model || "",
          max_attempts: spec.maxAttempts || 3
        })
      }).then(function (r) {
        if (!r.ok) {
          return r.text().then(function (t) { throw apiError("POST /api/upload-audits", r.status, t); });
        }
        return r.json();
      }).then(function (p) {
        return normaliseRun(p.audit);
      }).catch(function (err) {
        if (err && (err.code === "NOT_FOUND" || err.code === "API_ERROR")) throw err;
        var net = new Error(unreachable(base));
        net.code = "NO_BACKEND";
        throw net;
      });
    },
    listUploadAudits: function () {
      return this._get("/api/upload-audits").then(function (p) { return p.audits || []; });
    },
    getUploadAudit: function (id) {
      return this._get("/api/upload-audits/" + encodeURIComponent(id)).then(function (p) {
        return normaliseRun(p.audit);
      });
    },
    downloadUploadReport: function (id, format) {
      var base = this.baseUrl();
      if (!base) return Promise.reject(Object.assign(new Error("No API base URL configured."), { code: "NO_BACKEND" }));
      return fetch(base + "/api/upload-audits/" + encodeURIComponent(id) + "/download?format=" + encodeURIComponent(format))
        .then(function (r) {
          if (!r.ok) {
            return r.text().then(function (t) { throw apiError("GET upload report download", r.status, t); });
          }
          return r.blob().then(function (blob) {
            return { blob: blob, filename: "upload-audit-" + id + "." + format, mock: false };
          });
        }).catch(function (err) {
          if (err && (err.code === "NOT_FOUND" || err.code === "API_ERROR")) throw err;
          var net = new Error(unreachable(base));
          net.code = "NO_BACKEND";
          throw net;
        });
    },
    listDatasets: function () {
      return this._get("/api/datasets").then(function (p) { return p.datasets || []; });
    },
    listRuns: function () {
      return this._get("/api/audits").then(function (p) { return p.runs || []; });
    },
    getRun: function (id) {
      return this._get("/api/audits/" + encodeURIComponent(id)).then(function (p) {
        return normaliseRun(p.run);
      });
    },
    startRun: function (spec) {
      var base = this.baseUrl();
      if (!base) {
        return Promise.reject(Object.assign(
          new Error("No API base URL configured. Set one in Settings, then switch to real mode."),
          { code: "NO_BACKEND" }));
      }
      return fetch(base + "/api/audits", {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({
          dataset: spec && spec.dataset,
          documentation: spec && spec.documentation ? spec.documentation.text : "",
          notes: spec && spec.config && spec.config.out_dir ? ("out_dir=" + spec.config.out_dir) : ""
        })
      }).then(function (r) {
        if (r.status === 201 || r.ok) return r.json();
        return r.text().then(function (t) { throw apiError("POST /api/audits", r.status, t); });
      }).then(function (p) { return normaliseRun(p.run); })
      .catch(function (err) {
        if (err && (err.code === "NOT_FOUND" || err.code === "API_ERROR")) throw err;
        var net = new Error(unreachable(base));
        net.code = "NO_BACKEND";
        throw net;
      });
    },
    advanceRun: function (id) {
      // Deterministic audits complete synchronously server-side; there is no
      // intermediate state to advance. Re-read the run instead of simulating steps.
      return this.getRun(id);
    },
    deleteRun: function () {
      return Promise.reject(Object.assign(
        new Error("Runs are immutable audit artifacts and cannot be deleted via the API."),
        { code: "UNSUPPORTED" }));
    },
    buildReport: function (id, format) {
      if (format !== "json" && format !== "csv") {
        return Promise.reject(Object.assign(
          new Error("Unsupported report format: " + format + ". Supported: json, csv."),
          { code: "VALIDATION" }));
      }
      return this.getRun(id).then(function (run) {
        if (run.status !== "completed") {
          var err = new Error("Report unavailable: run is " + run.status + ", not completed.");
          err.code = "NOT_READY";
          throw err;
        }
        return { runId: id, format: format, mock: false };
      });
    },
    downloadReport: function (id, format) {
      var base = this.baseUrl();
      if (!base) return Promise.reject(Object.assign(new Error("No API base URL configured."), { code: "NO_BACKEND" }));
      return fetch(base + "/api/reports/" + encodeURIComponent(id) + "/download?format=" + encodeURIComponent(format))
        .then(function (r) {
          if (!r.ok) {
            return r.text().then(function (t) { throw apiError("GET report download", r.status, t); });
          }
          return r.blob().then(function (blob) {
            return { blob: blob, filename: "deterministic-audit-" + id + "." + format, mock: false };
          });
        }).catch(function (err) {
          if (err && (err.code === "NOT_FOUND" || err.code === "API_ERROR")) throw err;
          var net = new Error(unreachable(base));
          net.code = "NO_BACKEND";
          throw net;
        });
    }
  };

  // Mock mode has no model: extraction is explicitly unavailable there, so a mock
  // result can never be mistaken for model output. Real mode calls the API below.
  MockService.startExtraction = function () {
    return Promise.reject(Object.assign(
      new Error("LLM extraction needs the loopback API and its server-side credentials. " +
        "Sample data has no model. Connect the API in Settings."),
      { code: "LLM_MOCK_UNAVAILABLE" }));
  };

  // A CSV upload audit needs both a model and the deterministic checkers, so it is
  // unavailable in mock mode rather than simulated.
  MockService.uploadAudit = function () {
    return Promise.reject(Object.assign(
      new Error("CSV upload audits need the loopback API and its server-side credentials. " +
        "Sample data has no model. Connect the API in Settings."),
      { code: "LLM_MOCK_UNAVAILABLE" }));
  };

  // Mock mode never stores uploads, so there is nothing to list or reopen.
  MockService.listUploadAudits = function () { return Promise.resolve([]); };
  MockService.getUploadAudit = function () {
    return Promise.reject(Object.assign(
      new Error("CSV audits are saved by the local API. Turn it on in Settings to open this one."),
      { code: "LLM_MOCK_UNAVAILABLE" }));
  };

  MockService.downloadUploadReport = function () {
    return Promise.reject(Object.assign(
      new Error("Upload reports come from the loopback API; there are none with sample data."),
      { code: "LLM_MOCK_UNAVAILABLE" }));
  };

  // Mock-side download helper shared with reports.html (bytes built from the stored run).
  MockService.downloadReport = function (id, format) {
    return this.buildReport(id, format).then(function (rep) {
      var text = format === "json"
        ? JSON.stringify(rep.run, null, 2)
        : toCsv(rep.run);
      var name = format === "json" ? "extraction-results.json" : "extraction-results.csv";
      return { blob: new Blob([text], { type: format === "json" ? "application/json" : "text/csv" }), filename: name, mock: true };
    });
  };

  window.DCA_API = {
    MISSING_ENDPOINTS: MISSING_ENDPOINTS,
    NO_KEY: NO_KEY,
    forMode: function (mode) { return mode === "real" ? RealService : MockService; },
    current: function () {
      return (window.DCA && window.DCA.isMockMode()) ? MockService : RealService;
    }
  };
})();
