/* DataCard Auditor frontend — input validation.
   Rules come from frontend/data/config.json, which documents constraints derived
   from the backend (see its _comment). Files are read locally in the browser;
   nothing is uploaded anywhere while no backend endpoint exists.
*/

(function () {
  "use strict";

  var configPromise = null;

  function getConfig() {
    if (!configPromise) {
      configPromise = fetch("data/config.json").then(function (r) {
        if (!r.ok) throw new Error("Could not load data/config.json");
        return r.json();
      });
    }
    return configPromise;
  }

  function extOf(name) {
    var i = name.lastIndexOf(".");
    return i < 0 ? "" : name.slice(i).toLowerCase();
  }

  function fmtBytes(n) {
    if (n < 1024) return n + " B";
    if (n < 1048576) return (n / 1024).toFixed(1) + " KB";
    return (n / 1048576).toFixed(1) + " MB";
  }

  // Documentation file chosen in the browser: extension + non-empty + size cap.
  function validateDocFile(file, config) {
    var errors = [];
    if (!file) {
      errors.push("No documentation file selected.");
      return { ok: false, errors: errors };
    }
    var allowed = config.documentationSource.localReadExtensions;
    if (allowed.indexOf(extOf(file.name)) < 0) {
      errors.push("Unsupported documentation type “" + file.name + "”. Use " +
        allowed.join(", ") + ", or paste the text instead.");
    }
    if (file.size === 0) errors.push("The file is empty.");
    if (file.size > config.documentationSource.maxChars) {
      errors.push("The file is larger than the " +
        fmtBytes(config.documentationSource.maxChars) + " local-read limit.");
    }
    return { ok: errors.length === 0, errors: errors };
  }

  // CSV dataset chosen in the browser for a real upload audit: extension + non-empty + cap.
  function validateCsvFile(file, config) {
    var errors = [];
    if (!file) {
      errors.push("No CSV file selected.");
      return { ok: false, errors: errors };
    }
    var limits = (config && config.uploadLimits) || {};
    var allowed = limits.csvExtensions || [".csv"];
    if (allowed.indexOf(extOf(file.name)) < 0) {
      errors.push("Unsupported dataset type “" + file.name + "”. Use " + allowed.join(", ") + ".");
    }
    if (file.size === 0) errors.push("The CSV file is empty.");
    if (limits.maxCsvBytes && file.size > limits.maxCsvBytes) {
      errors.push("The CSV file is larger than the " + fmtBytes(limits.maxCsvBytes) + " upload limit.");
    }
    return { ok: errors.length === 0, errors: errors };
  }

  function validateDocText(text, config) {
    var errors = [];
    var body = (text || "").trim();
    if (!body) errors.push("Documentation text is required — paste it or choose a file.");
    if (body.length > config.documentationSource.maxChars) {
      errors.push("Documentation exceeds the local-read limit; shorten it or split the audit.");
    }
    return { ok: errors.length === 0, errors: errors, text: body };
  }

  // Dataset source: registry id must exist in the bundled register, or a plausible
  // owner/name Hugging Face id (matches the download CLI --only contract).
  function validateDatasetSource(mode, value, register) {
    var errors = [];
    var clean = (value || "").trim();
    if (mode === "registry") {
      var known = register && register.datasets
        ? register.datasets.map(function (d) { return d.id; }) : [];
      if (!clean) errors.push("Choose a registry dataset.");
      else if (known.length && known.indexOf(clean) < 0) {
        errors.push("Unknown registry dataset: " + clean);
      }
    } else {
      if (!clean) errors.push("Enter a Hugging Face dataset id (owner/name).");
      else if (!/^[^/\s]+\/[^/\s]+$/.test(clean)) {
        errors.push("Use the owner/name form, e.g. scikit-learn/iris.");
      }
    }
    return { ok: errors.length === 0, errors: errors, value: clean };
  }

  function validateConfig(values, config) {
    var errors = [];
    var out = {};
    (config.extractionConfig.optional || []).forEach(function (opt) {
      var v = values[opt.name];
      if (opt.name === "max_attempts") {
        var n = parseInt(v, 10);
        if (isNaN(n) || n < opt.min || n > opt.max) {
          errors.push("Retries per dataset must be between " + opt.min + " and " + opt.max + ".");
        } else {
          out.max_attempts = n;
        }
      } else if (opt.name === "model") {
        out.model = (v || "").trim();
      } else if (opt.name === "out_dir") {
        out.out_dir = (v || "").trim();
      }
    });
    return { ok: errors.length === 0, errors: errors, values: out };
  }

  function readFileAsText(file) {
    return new Promise(function (resolve, reject) {
      var reader = new FileReader();
      reader.onload = function () { resolve(String(reader.result || "")); };
      reader.onerror = function () { reject(new Error("Could not read " + file.name)); };
      reader.readAsText(file);
    });
  }

  window.DCA_VALIDATE = {
    getConfig: getConfig,
    validateCsvFile: validateCsvFile,
    validateDocFile: validateDocFile,
    validateDocText: validateDocText,
    validateDatasetSource: validateDatasetSource,
    validateConfig: validateConfig,
    readFileAsText: readFileAsText,
    fmtBytes: fmtBytes
  };
})();
