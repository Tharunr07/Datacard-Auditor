"""Build independent expected-verdict annotations for benchmark v1.1-corrected.

This script intentionally does NOT use the project's checker modules and does NOT
read checker/verdict output artifacts. It computes evidence directly from the
materialized local datasets and the corrected claim register.

It is an evidence-gathering procedure, separate from the project checker code.
"""
from __future__ import annotations

import csv
import math
import re
from pathlib import Path

ROOT = Path(__file__).resolve().parents[3]
CLAIMS = ROOT / "evaluation/benchmark/v1.1-corrected/claims.corrected.csv"
REGISTRY = ROOT / "pilot/datasets/registry.csv"
RAW = ROOT / "pilot/datasets/raw"
OUT = ROOT / "evaluation/benchmark/v1.1-corrected/expected-verdicts.annotation.csv"

# Source of truth policy (recorded per row as well):
# - Use the local materialized HF save_to_disk dataset under pilot/datasets/raw/<slug>.
# - No claim in the frozen register specifies config or split.
# - Therefore the source of truth is all materialized splits concatenated (same as
#   the existing loader's documented behavior), with split names recorded.
# - If the local materialization is missing, the claim is marked REVIEW_REQUIRED /
#   CANNOT_VERIFY with an explicit evidence note (no guessing).


def slug(name: str) -> str:
    return name.replace("/", "__")


def load_table(dataset: str):
    dest = RAW / slug(dataset)
    if not dest.is_dir():
        return None, f"missing local materialization: {dest.relative_to(ROOT).as_posix()}"
    import pyarrow.ipc as ipc
    import pyarrow as pa

    splits = []
    if (dest / "dataset_dict.json").exists():
        for child in sorted(dest.iterdir()):
            if child.is_dir():
                splits.append(child)
    if not splits:
        splits = [dest]
    tables = []
    split_names = []
    for s in splits:
        arrows = sorted(s.glob("*.arrow"))
        if not arrows:
            continue
        for ap in arrows:
            with pa.OSFile(str(ap), "rb") as src:
                try:
                    reader = ipc.open_file(src)
                    t = reader.read_all()
                except Exception:
                    src = pa.OSFile(str(ap), "rb")
                    reader = ipc.open_stream(src)
                    t = reader.read_all()
            tables.append(t)
            split_names.append(s.name)
    if not tables:
        return None, f"no arrow data found under {dest.relative_to(ROOT).as_posix()}"
    table = pa.concat_tables(tables, promote_options="default") if len(tables) > 1 else tables[0]
    cols = {name: table.column(name).to_pylist() for name in table.column_names}
    source = dest.relative_to(ROOT).as_posix()
    return {"columns": cols, "n": table.num_rows, "split_names": sorted(set(split_names)), "source": source}, None


def is_missing(v):
    if v is None:
        return True
    if isinstance(v, float) and math.isnan(v):
        return True
    if isinstance(v, str) and v.strip() == "":
        return True
    return False


def as_number(v):
    if isinstance(v, bool):
        return None
    if isinstance(v, (int, float)):
        if isinstance(v, float) and math.isnan(v):
            return None
        return float(v)
    if isinstance(v, str):
        s = v.strip().replace(",", "")
        if s == "":
            return None
        if re.fullmatch(r"[+-]?\d+", s):
            return float(int(s))
        if re.fullmatch(r"[+-]?\d+\.\d+", s):
            return float(s)
    return None


def parse_expected_number(s: str):
    s = s.strip().replace(",", "").replace(" ", "")
    m = re.fullmatch(r"[+-]?\d+(?:\.\d+)?", s)
    if m:
        return float(s)
    return None


def verdict_row_count(claim, table):
    ev = claim["expected_value"].strip()
    n = parse_expected_number(ev)
    if n is None:
        m = re.search(r"(\d[\d,]*)", ev)
        if not m:
            return "AMBIGUOUS", "expected row count is not a single numeric value", f"rows={table['n']}; expected={ev!r}", False
        n = float(m.group(1).replace(",", ""))
        if re.search(r"\d\s*[-\u2013]\s*\d", ev) or "~" in ev or "approx" in ev.lower():
            return "AMBIGUOUS", f"row-count expectation is approximate/ranged ({ev!r}); actual rows={table['n']}", f"rows={table['n']}", True
    actual = table["n"]
    ok = abs(actual - n) < 1e-9
    return ("CONFIRMED" if ok else "CONTRADICTED"), f"materialized row count={actual}; expected={ev}", f"rows={actual}", False


def verdict_column_presence(claim, table):
    cols = set(table["columns"].keys())
    ref = claim["referenced_column"].strip()
    ev = claim["expected_value"].strip()
    quote = claim["quote"]
    referenced = []
    if ref:
        parts = [p.strip().strip("`") for p in re.split(r"[;,/]", ref) if p.strip()]
        if len(parts) == 1:
            p = parts[0]
            if p in cols:
                referenced = [p]
            else:
                maybe = [x.strip().strip("`") for x in p.split() if x.strip()]
                if maybe and all(m in cols for m in maybe):
                    referenced = maybe
                else:
                    referenced = [p]
        else:
            referenced = parts

    m = re.search(r"(\d+)\s*(?:columns|features|keys|fields)\b", (ev + " " + quote).lower())
    if (not referenced or referenced == [""]) and m:
        expected_n = int(m.group(1))
        actual_n = len(cols)
        ok = actual_n == expected_n
        return ("CONFIRMED" if ok else "CONTRADICTED"), f"materialized column count={actual_n}; expected={expected_n}", f"columns={actual_n}", False
    if not referenced or referenced == [""]:
        return "AMBIGUOUS", "no concrete referenced column name; only descriptive presence claim", f"columns={len(cols)}", True

    missing = [c for c in referenced if c not in cols]
    type_tokens = {"int64", "int32", "int16", "int8", "float64", "float32", "double", "float",
                   "integer", "numeric", "string", "str", "bool", "boolean", "datetime", "date", "category", "object"}
    ev_lower = ev.lower().strip().strip("`")
    type_expected = ev_lower in type_tokens or ev_lower in {"numeric years", "num?rico"}
    if missing:
        if m and not any(c in cols for c in referenced):
            expected_n = int(m.group(1))
            actual_n = len(cols)
            ok = actual_n == expected_n
            return ("CONFIRMED" if ok else "CONTRADICTED"), f"reference is a count label, not column names; materialized column count={actual_n}; expected={expected_n}", f"columns={actual_n}", False
        return "CONTRADICTED", f"referenced column(s) missing: {missing[:5]}", f"missing={missing[:5]}; available_count={len(cols)}", False

    if type_expected:
        obs_types = []
        for c in referenced:
            vals = [v for v in table["columns"][c] if not is_missing(v)]
            if not vals:
                obs_types.append("empty")
                continue
            if all(isinstance(v, bool) for v in vals):
                obs_types.append("boolean")
            elif all(isinstance(v, int) and not isinstance(v, bool) for v in vals):
                obs_types.append("integer")
            elif all(isinstance(v, (int, float)) and not isinstance(v, bool) for v in vals):
                obs_types.append("numeric")
            else:
                obs_types.append("string")
        exp_norm = "integer" if ev_lower in {"int64", "int32", "int16", "int8", "integer"} else (
            "numeric" if ev_lower in {"float64", "float32", "double", "float", "numeric", "numeric years", "num?rico"} else ev_lower)
        ok = all(t == exp_norm or (exp_norm == "numeric" and t in {"integer", "numeric"}) or (exp_norm == "string" and t == "string") for t in obs_types)
        return ("CONFIRMED" if ok else "CONTRADICTED"), f"columns present; observed types={obs_types}; expected type token={ev!r}", f"types={obs_types}", False

    return "CONFIRMED", "referenced column(s) present; expected value is descriptive (not an explicit type token) so only presence was evidence-checked", f"present={referenced[:5]}", False


def verdict_missing_values(claim, table):
    ref = claim["referenced_column"].strip()
    ev = claim["expected_value"].strip().lower()
    cols = table["columns"]
    targets = [p.strip().strip("`") for p in re.split(r"[;,/]", ref) if p.strip()] if ref else list(cols.keys())
    if not targets:
        targets = list(cols.keys())
    missing_cols = [c for c in targets if c not in cols]
    if missing_cols:
        return "CONTRADICTED", f"referenced column(s) missing: {missing_cols[:5]}", f"missing_cols={missing_cols[:5]}", False
    total_missing = 0
    for c in targets:
        total_missing += sum(1 for v in cols[c] if is_missing(v))
    if "no missing" in ev or ev in {"0", "0 missing", "none"} or "0 null" in ev or "0%" in ev:
        ok = total_missing == 0
        return ("CONFIRMED" if ok else "CONTRADICTED"), f"missing cells across {len(targets)} column(s) = {total_missing}; expected no missing", f"missing={total_missing}; n={table['n']}", False
    m = re.search(r"(\d[\d,]*)", ev)
    if m and ("missing" in ev or "null" in ev or "%" in ev or ev.strip().isdigit()):
        expected = int(m.group(1).replace(",", ""))
        ok = total_missing == expected
        return ("CONFIRMED" if ok else "CONTRADICTED"), f"missing cells={total_missing}; expected={expected}", f"missing={total_missing}", False
    return "AMBIGUOUS", "missing-values expectation is not a concrete count/zero assertion", f"missing={total_missing}; expected={claim['expected_value']!r}", True


def verdict_duplicates(claim, table):
    ev = claim["expected_value"].strip().lower()
    cols = table["columns"]
    rows = list(zip(*[cols[k] for k in cols.keys()])) if cols else []
    dup_count = len(rows) - len(set(rows))
    if "no duplicate" in ev or ev in {"0", "none"} or "0 duplicate" in ev:
        ok = dup_count == 0
        return ("CONFIRMED" if ok else "CONTRADICTED"), f"duplicate row count={dup_count}", f"duplicates={dup_count}; rows={len(rows)}", False
    m = re.search(r"(\d[\d,]*)", ev)
    if m:
        expected = int(m.group(1).replace(",", ""))
        ok = dup_count == expected
        return ("CONFIRMED" if ok else "CONTRADICTED"), f"duplicate row count={dup_count}; expected={expected}", f"duplicates={dup_count}", False
    if "intentional" in ev or "present by design" in ev or "expected" in ev:
        return "AMBIGUOUS", "claim states duplicates are intentional/present; intent is not verifiable from table alone", f"duplicates={dup_count}", True
    return "AMBIGUOUS", "duplicate expectation not concretely checkable from data alone", f"duplicates={dup_count}; expected={claim['expected_value']!r}", True


def parse_date_like(v):
    if v is None:
        return None
    if hasattr(v, "isoformat"):
        return str(v.isoformat())[:10]
    s = str(v).strip()
    if not s:
        return None
    m = re.match(r"(\d{4}-\d{2}-\d{2})", s)
    if m:
        return m.group(1)
    m = re.match(r"(\d{4}/\d{2}/\d{2})", s)
    if m:
        return m.group(1).replace("/", "-")
    return None


def verdict_date_range(claim, table):
    ref = claim["referenced_column"].strip()
    ev = claim["expected_value"].strip()
    cols = table["columns"]
    col = ref.split(";")[0].strip().strip("`") if ref else ""
    if not col or col not in cols:
        return "AMBIGUOUS", f"date range references column {ref!r} which is missing/unspecified", f"ref={ref!r}", True
    vals = [parse_date_like(v) for v in cols[col]]
    vals = [v for v in vals if v is not None]
    if not vals:
        return "CANNOT_VERIFY", f"column {col!r} has no parseable date-like values", f"col={col}", True
    actual_min, actual_max = min(vals), max(vals)
    dates = re.findall(r"\d{4}-\d{2}-\d{2}", ev)
    if len(dates) >= 2:
        exp_min, exp_max = dates[0], dates[1]
        if actual_min >= exp_min and actual_max <= exp_max:
            return "CONFIRMED", f"actual {actual_min}..{actual_max} within expected {exp_min}..{exp_max}", f"min={actual_min};max={actual_max}", False
        return "CONTRADICTED", f"actual {actual_min}..{actual_max} outside expected {exp_min}..{exp_max}", f"min={actual_min};max={actual_max}", False
    years_only = re.findall(r"\b(19\d{2}|20\d{2})\b", ev)
    if len(years_only) >= 2:
        ok = actual_min[:4] >= years_only[0] and actual_max[:4] <= years_only[-1]
        return ("CONFIRMED" if ok else "CONTRADICTED"), f"actual {actual_min}..{actual_max}; expected years {years_only[0]}-{years_only[-1]}", f"min={actual_min};max={actual_max}", False
    if len(years_only) == 1:
        return "AMBIGUOUS", f"single year mentioned ({years_only[0]}) but claim is date range; actual {actual_min}..{actual_max}", f"min={actual_min};max={actual_max}", True
    return "AMBIGUOUS", f"could not parse concrete expected date range: {ev!r}", f"min={actual_min};max={actual_max}", True


def verdict_value_range(claim, table):
    ref = claim["referenced_column"].strip()
    ev = claim["expected_value"].strip()
    cols = table["columns"]
    col = ref.split(";")[0].strip().strip("`").split()[0] if ref else ""
    if not col or col not in cols:
        candidates = [p.strip().strip("`") for p in re.split(r"[;,/ ]", ref) if p.strip() and p.strip().strip("`") in cols]
        if candidates:
            col = candidates[0]
        else:
            return "AMBIGUOUS", f"value-range references column {ref!r} not found as a single concrete column", f"ref={ref!r}", True
    values = cols[col]
    non_missing = [v for v in values if not is_missing(v)]
    nums = [as_number(v) for v in non_missing]
    nums = [n for n in nums if n is not None]
    m = re.search(r"(-?\d[\d,]*(?:\.\d+)?)\s*(?:<=|to|[-\u2013])\s*\w+\s*(?:<=|to|[-\u2013])\s*(-?\d[\d,]*(?:\.\d+)?)", ev.lower())
    if not m:
        m = re.search(r"(-?\d[\d,]*(?:\.\d+)?)\s*[-\u2013]\s*(-?\d[\d,]*(?:\.\d+)?)", ev)
    if m and len(nums) > 0:
        lo, hi = float(m.group(1).replace(',', '')), float(m.group(2).replace(',', ''))
        actual_min, actual_max = min(nums), max(nums)
        ok = actual_min >= lo - 1e-9 and actual_max <= hi + 1e-9
        return ("CONFIRMED" if ok else "CONTRADICTED"), f"actual numeric range {actual_min}..{actual_max}; expected {lo}..{hi}", f"min={actual_min};max={actual_max};n={len(nums)}", False
    m2 = re.fullmatch(r"\s*(-?\d+)\s*[-\u2013]\s*(-?\d+)\s*", ev)
    if m2 and len(nums) > 0:
        lo, hi = int(m2.group(1)), int(m2.group(2))
        actual_min, actual_max = min(nums), max(nums)
        ok = actual_min >= lo and actual_max <= hi
        return ("CONFIRMED" if ok else "CONTRADICTED"), f"actual numeric range {actual_min}..{actual_max}; expected {lo}..{hi}", f"min={actual_min};max={actual_max}", False
    return "AMBIGUOUS", "value-range expectation could not be parsed into a concrete numeric interval; manual review required", f"col={col}; expected={ev!r}", True


def verdict_class_balance(claim, table):
    return "AMBIGUOUS", "class/group balance claim requires claim-specific semantic interpretation; no automatic label assigned", f"expected={claim['expected_value'][:120]!r}", True


def main():
    rows = list(csv.DictReader(CLAIMS.open(encoding="utf-8")))
    tables = {}
    errors = {}
    out_rows = []
    for claim in rows:
        ds = claim["dataset"]
        if ds not in tables and ds not in errors:
            t, err = load_table(ds)
            if err:
                errors[ds] = err
            else:
                tables[ds] = t
        table = tables.get(ds)
        source = table["source"] if table else (RAW / slug(ds)).relative_to(ROOT).as_posix()
        split_names = ",".join(table["split_names"]) if table else ""
        review_required = False
        if table is None:
            verdict = "CANNOT_VERIFY"
            rationale = f"Actual dataset not materialized locally; cannot inspect evidence. {errors.get(ds,'')}"
            evidence = errors.get(ds, "")
            review_required = True
        else:
            ct = claim["claim_type"]
            if ct == "row count":
                verdict, rationale, evidence, review_required = verdict_row_count(claim, table)
            elif ct == "column presence/types":
                verdict, rationale, evidence, review_required = verdict_column_presence(claim, table)
            elif ct == "missing values":
                verdict, rationale, evidence, review_required = verdict_missing_values(claim, table)
            elif ct == "date range":
                verdict, rationale, evidence, review_required = verdict_date_range(claim, table)
            elif ct == "value range":
                verdict, rationale, evidence, review_required = verdict_value_range(claim, table)
            elif ct == "class/group balance":
                verdict, rationale, evidence, review_required = verdict_class_balance(claim, table)
            elif ct == "duplicates":
                verdict, rationale, evidence, review_required = verdict_duplicates(claim, table)
            else:
                if claim["testability"] == "cannot-verify":
                    verdict = "CANNOT_VERIFY"
                    rationale = "Claim type/testability indicates no deterministic dataset check; marked cannot-verify based on claim metadata and documentation nature."
                    evidence = f"claim_type={ct}; testability={claim['testability']}"
                    review_required = False
                elif claim["testability"] == "ambiguous":
                    verdict = "AMBIGUOUS"
                    rationale = "Claim marked ambiguous in source register; no deterministic evidence resolves it."
                    evidence = f"claim_type={ct}; testability={claim['testability']}"
                    review_required = True
                else:
                    verdict = "CANNOT_VERIFY"
                    rationale = "No independent evidence rule implemented for this claim type; requires manual review."
                    evidence = f"claim_type={ct}"
                    review_required = True

        if verdict not in {"CONFIRMED", "CONTRADICTED", "AMBIGUOUS", "CANNOT_VERIFY"}:
            verdict = "CANNOT_VERIFY"
            review_required = True

        out_rows.append({
            "claim_id": claim["claim_id"],
            "dataset": ds,
            "claim_type": claim["claim_type"],
            "expected_verdict": verdict,
            "review_required": "yes" if review_required else "no",
            "rationale": rationale,
            "evidence_ref": f"{source} | splits={split_names} | {evidence}",
            "source_of_truth": f"{source} (splits: {split_names or 'n/a'}; config=default; no claim-level split/config specified)",
            "annotator": "independent-evidence-script-v1 (agent-generated, no checker output)",
            "annotation_date": "2026-12-24",
            "based_on_corrected_claim": "yes",
        })

    with OUT.open("w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=list(out_rows[0].keys()))
        w.writeheader()
        w.writerows(out_rows)

    from collections import Counter
    c = Counter(r["expected_verdict"] for r in out_rows)
    rr = sum(1 for r in out_rows if r["review_required"] == "yes")
    print("rows", len(out_rows))
    print("counts", dict(c))
    print("review_required", rr)


if __name__ == "__main__":
    main()
