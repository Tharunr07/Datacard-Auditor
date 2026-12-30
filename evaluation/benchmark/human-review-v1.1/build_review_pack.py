"""Build the blind human-review pack for benchmark v1.1-corrected.

Reads the corrected register, the review queue, the correction candidates and the local raw
datasets. It never reads or imports checker code or checker output, and it never writes to
the v1.1-corrected directory. The reviewer-facing files (review-items.json, review.html) hold
observations only: no provisional verdicts and no proposals.
"""
from __future__ import annotations

import csv
import json
import math
import random
import re
from collections import Counter, defaultdict
from pathlib import Path

import pyarrow as pa
import pyarrow.ipc as ipc

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[2]
BENCH = ROOT / "evaluation/benchmark/v1.1-corrected"
RAW = ROOT / "pilot/datasets/raw"
# Files the default load does not materialise, downloaded separately at the registry revisions.
AIR = RAW / "_review-files/AkshayKarthick__india-weather-air-quality/air_quality_daily.csv"
CITIES = RAW / "_review-files/AkshayKarthick__india-weather-air-quality/cities.csv"
FIRE = RAW / "_review-files/moritzrengert1__wildfire_global/metadata.csv"
FILES_ADDED = "2026-12-28T04:44:03Z"


def read_csv(p):
    with p.open(encoding="utf-8", newline="") as f:
        return list(csv.DictReader(f))


CLAIMS = {r["claim_id"]: r for r in read_csv(BENCH / "claims.corrected.csv")}
QUEUE = [r["claim_id"] for r in read_csv(BENCH / "review-queue.csv")]
CANDS = [r for r in read_csv(BENCH / "corrections.csv") if r["status"] == "reviewed_not_applied"]
REV = {r["dataset_name"]: r["dataset_revision"] for r in read_csv(ROOT / "pilot/datasets/registry.csv")}


def load(slug, split="train"):
    parts = [ipc.open_stream(pa.memory_map(str(f))).read_all() for f in sorted((RAW / slug / split).glob("*.arrow"))]
    t = pa.concat_tables(parts)
    return {c: t.column(c).to_pylist() for c in t.column_names}, t.num_rows, t.schema


def counts(vals):
    return ", ".join(f"{k!r}: {v:,}" for k, v in sorted(Counter(vals).items(), key=lambda x: -x[1]))


def cid(n):
    return f"CLM-{n:04d}"


EV: dict[str, str] = {}
SCOPES: dict[str, list[str]] = {}
EXTRA: dict[str, str] = {}
UPDATED: set[str] = set()
SAMPLE_SIZE, SAMPLE_SEED = 40, 20261228
SECOND_SIZE, SECOND_SEED = 30, 20261229


def ev(n, text, scopes=None):
    EV[cid(n)] = text
    if scopes:
        SCOPES[cid(n)] = scopes


def extra(n, why):
    EXTRA[cid(n)] = why


def gather_files():
    def new(n, text, scopes=None):
        ev(n, text, scopes)
        UPDATED.add(cid(n))

    fs = ["named file", "whole dataset (weather only)"]
    air, cities = read_csv(AIR), read_csv(CITIES)
    n = len(air)
    af, cf = "air_quality_daily.csv", "cities.csv"

    def column(rows, name, col):
        if col not in rows[0]:
            return f"{name} ({len(rows):,} rows) has no column {col}."
        v = [r[col] for r in rows]
        try:
            nums = [float(x) for x in v if x]
            shape = f"numeric, min {min(nums):g}, max {max(nums):g}"
        except ValueError:
            c = Counter(v)
            shape = f"text, {len(c)} distinct values" + (f" ({counts(v)})" if len(c) <= 8 else f", e.g. {v[0]!r}")
        return f"{name} ({len(rows):,} rows) has a column {col}: {shape}, {v.count('')} blank."

    new(59, f"{af}: {n:,} rows.", fs)
    new(60, f"{cf}: {len(cities)} rows.", fs)
    new(63, f"{af}: date from {min(r['date'] for r in air)} to {max(r['date'] for r in air)}.", fs)
    g = defaultdict(list)
    for r in air:
        g[r["city"]].append(float(r["india_aqi_pm"]))
    m = sorted(((sum(v) / len(v), k) for k, v in g.items()), reverse=True)
    fmt = lambda xs: ", ".join(f"{k} {v:.2f}" for v, k in xs)  # noqa: E731
    new(64, f"{af}, mean india_aqi_pm by city. Highest five: {fmt(m[:5])}. Lowest five: {fmt(m[::-1][:5])}.", fs)
    new(68, f"{af}: india_aqi max {max(float(r['india_aqi']) for r in air):g}, equal to 500 in {sum(float(r['india_aqi']) == 500 for r in air)} rows. india_aqi_pm max {max(float(r['india_aqi_pm']) for r in air):g}, equal to 500 in {sum(float(r['india_aqi_pm']) == 500 for r in air)} rows.", fs)
    new(69, f"{af}: india_aqi_category {counts(r['india_aqi_category'] for r in air)}.", fs)
    new(70, f"{af}: hours_available {counts(r['hours_available'] for r in air)}.", fs)
    o3 = sum(r["dominant_pollutant"] == "O3" for r in air)
    new(71, f"{af}: dominant_pollutant is O3 in {o3:,} of {n:,} rows ({100 * o3 / n:.2f}%).", fs)
    pol = ("pm2_5_mean", "pm10_mean", "no2_mean", "so2_mean", "o3_8h_max", "co_8h_max")
    have = Counter(sum(bool(r[c]) for c in pol) for r in air)
    new(72, f"{af}: india_aqi is blank in {sum(not r['india_aqi'] for r in air)} rows. Number of the six pollutants present per row: {dict(have)}. No row has fewer than three pollutants, so the rule for such days never applies in this file.", fs)
    why = "The provisional label was computed on weather_daily.csv."
    for num in (59, 63, 72, *range(179, 198)):
        extra(num, f"The claim is about {af}. {why}")
    for num in (60, *range(198, 204)):
        extra(num, f"The claim is about {cf}. {why}")
    for num in range(179, 204):
        rows, name = (air, af) if num < 198 else (cities, cf)
        new(num, column(rows, name, CLAIMS[cid(num)]["referenced_column"]), fs)

    fire = read_csv(FIRE)
    n = len(fire)
    burn = [r for r in fire if r["kind"] == "burn"]
    pre = f"metadata.csv ({n:,} rows): "
    new(14, pre + f"continent {counts(r['continent'] for r in fire)}. ecosystem_group {counts(r['ecosystem_group'] for r in fire)}.")
    new(15, pre + f"kind {counts(r['kind'] for r in fire)}.")
    new(16, pre + f"severity3_label {counts(r['severity3_label'] for r in fire)}. All -1 rows have kind = neg: {all(r['kind'] == 'neg' for r in fire if r['severity3_label'] == '-1')}; their severity3_label_name is {counts(r['severity3_label_name'] for r in fire if r['severity3_label'] == '-1')}.")
    new(17, pre + f"ecosystem_group {counts(r['ecosystem_group'] for r in fire)}.")
    new(18, pre + f"latitude_band {counts(r['latitude_band'] for r in fire)}.")
    sp = Counter(r["split"] for r in fire)
    es = defaultdict(set)
    for r in fire:
        es[r["event_id"]].add(r["split"])
    new(19, pre + "split " + ", ".join(f"{k} {sp[k]:,} ({100 * sp[k] / n:.1f}%)" for k in ("train", "val", "test")) + f". {len(es):,} distinct event_id, of which {sum(len(v) > 1 for v in es.values())} appear in more than one split.")
    bd = [float(r["dnbr_mean"]) for r in burn]
    bf = [float(r["burn_pixel_fraction_010"]) for r in burn]
    new(20, pre + f"in the {len(burn):,} burn rows, dnbr_mean has min {min(bd):.3f}, and {sum(x < 0.15 for x in bd):,} rows are below 0.15. burn_pixel_fraction_010 has min {min(bf):.3f}, and {sum(x < 0.10 for x in bf):,} rows are below 0.10. The card does not name the column or pixel cut-off its filters used.")
    pd = [int(r["post_days_from_burn"]) for r in fire]
    new(21, pre + f"post_days_from_burn from {min(pd)} to {max(pd)}; {sum(x > 25 for x in pd):,} rows are above 25 ({sum(int(r['post_days_from_burn']) > 25 for r in burn):,} of them burn rows).")
    for num in range(138, 149):
        new(num, column(fire, "metadata.csv", CLAIMS[cid(num)]["referenced_column"]))


def gather():
    d, n, _ = load("scikit-learn__adult-census-income")
    ev(1, f"{n:,} rows. age: min {min(d['age'])}, max {max(d['age'])}. fnlwgt: min {min(d['fnlwgt']):,}. hours.per.week: min {min(d['hours.per.week'])}. There is no AGI column. The card does not say which shipped column each CPS variable maps to.")
    ev(2, f"Columns: {', '.join(d)}. None is a date or year column.")
    ev(3, f"income: {counts(d['income'])}.")

    d, n, _ = load("scikit-learn__iris")
    row = lambda i: ", ".join(str(v[i]) for v in d.values())  # noqa: E731
    ev(5, f"{n} rows. Species: {counts(d['Species'])}.")
    ev(7, f"Shipped row with Id 35 ({', '.join(d)}): {row(34)}. The quote describes the value in Fisher's article and says the shipped fourth feature is an error.")
    ev(8, f"Shipped row with Id 38 ({', '.join(d)}): {row(37)}. The quote describes the values in Fisher's article and says the shipped second and third features are errors.")

    d, n, _ = load("avihayamor__US_flight-delay-2024")
    ad = d["arr_delay"]
    nul = sum(x is None for x in ad)
    ev(28, f"{n:,} rows. cancelled: {counts(d['cancelled'])}. arr_delay is missing in {nul} rows, of which {sum(x is None and c == 1 for x, c in zip(ad, d['cancelled']))} have cancelled = 1.")

    def means(col, lo=float("-inf"), hi=float("inf")):
        g = defaultdict(list)
        for k, v in zip(d[col], ad):
            if v is not None and lo <= v <= hi:
                g[k].append(v)
        return sorted(((sum(v) / len(v), k, len(v)) for k, v in g.items()), reverse=True)

    def top(m, want, k=5):
        lead = "; ".join(f"{x[1]} {x[0]:.1f} (n={x[2]})" for x in m[:k])
        return f"top {k}: {lead}. " + " ".join(f"{x[1]} ranks {i + 1} of {len(m)} at {x[0]:.1f} (n={x[2]})." for i, x in enumerate(m) if x[1] in want)

    note = "The card says it analysed 100,000 rows; the shipped file has 10,000."
    ev(30, f"Mean arr_delay by origin_state_nm, all rows: {top(means('origin_state_nm'), {'Florida'})} After applying the card's -100 to 300 minute filter: {top(means('origin_state_nm', -100, 300), {'Florida'})} {note}")
    ev(31, f"Mean arr_delay by op_unique_carrier, all rows: {top(means('op_unique_carrier'), {'B6', 'NK'})} After applying the card's -100 to 300 minute filter: {top(means('op_unique_carrier', -100, 300), {'B6', 'NK'})} {note}")

    d, n, _ = load("skrishna__heart_disease_uci", "test")
    for num, col in ((36, "sex"), (37, "cp"), (38, "fbs"), (39, "restecg"), (40, "slope"), (41, "ca"), (42, "thal"), (43, "target")):
        ev(num, f"{n} rows. {col}: {counts(d[col])}.")

    parts = {s: load("dhyann2815__india-crop-yield-prediction", s) for s in ("train", "test")}
    a = {k: parts["train"][0][k] + parts["test"][0][k] for k in parts["train"][0]}
    n = len(a["Year"])
    sizes = f"train {parts['train'][1]:,} rows; test {parts['test'][1]:,} rows; both splits together {n:,} rows"
    ev(48, f"Year: min {min(a['Year'])}, max {max(a['Year'])}, {len(set(a['Year']))} distinct years (both splits).")
    ev(49, f"State: {len(set(a['State']))} distinct values (both splits; also {len(set(parts['train'][0]['State']))} in train and {len(set(parts['test'][0]['State']))} in test).")
    ev(50, f"Crop: {len(set(a['Crop']))} distinct values (both splits; also {len(set(parts['train'][0]['Crop']))} in train and {len(set(parts['test'][0]['Crop']))} in test).")
    ev(54, f"Season: {counts(a['Season'])}.")
    named = {x.strip() for x in CLAIMS[cid(55)]["quote"].split(",")}
    ev(55, f"Names in the quote: {len(named)}. Distinct State values: {len(set(a['State']))}. In the quote but not the data: {sorted(named - set(a['State'])) or 'none'}. In the data but not the quote: {sorted(set(a['State']) - named) or 'none'}.")
    for num, s in ((159, "Kharif"), (160, "Rabi"), (161, "Whole Year"), (162, "Autumn"), (163, "Summer"), (164, "Winter")):
        c = {k: v[0]["Season"].count(s) for k, v in parts.items()}
        t = sum(c.values())
        ev(num, f"Season = {s}: {t:,} of {n:,} rows ({100 * t / n:.2f}%) across both splits; train {c['train']:,}, test {c['test']:,}.", ["both splits", "train", "test"])
    for num in (46, 47):
        ev(num, sizes + ".", ["named split", "whole dataset"])
        extra(num, "The quote names one split; the provisional label compared it with both splits together.")
    ev(51, f"Null cells across all {len(a)} columns and both splits: {sum(x is None for v in a.values() for x in v)}. Blank strings: {sum(isinstance(x, str) and not x.strip() for v in a.values() for x in v)}.")
    extra(51, "The register's referenced_column is the phrase 'all columns'; the script looked for a column with that name.")

    r, w = load("codesignal__wine-quality", "red")[1], load("codesignal__wine-quality", "white")[1]
    for num in (10, 11):
        ev(num, f"red {r:,} rows; white {w:,} rows; both splits together {r + w:,} rows.", ["named split", "whole dataset"])
        extra(num, "The quote names one split; the provisional label compared it with both splits together.")

    d, n, _ = load("AkshayKarthick__india-weather-air-quality")
    ev(61, f"city: {len(set(d['city']))} distinct values in the local copy, which is weather_daily.csv only.")
    gather_files()

    for num in range(74, 82):
        ev(num, "Not available locally: the download was skipped by operator decision (40,081 JSON files). Only the dataset card can be read.")
    d, n, _ = load("inGeniia__german-credit-risk_credit-scoring_mlp")
    ev(83, f"{n:,} rows. Job: {counts(d['Job'])}.")
    ev(84, f"{n:,} rows. Risk: {counts(d['Risk'])}.")

    d, n, schema = load("SAMPOQ__supply-chain-10k")
    # The publisher ships two monthly CSVs that the default load concatenates. Rows of the second
    # file start where collected_at jumps; assert the split rather than assume it.
    k = next(i for i in range(1, n) if d["collected_at"][i] >= "2026-09-01")
    assert all(x < "2026-09-01" for x in d["collected_at"][:k]) and all(x >= "2026-09-01" for x in d["collected_at"][k:])
    snap = {"July snapshot": slice(0, k), "August snapshot": slice(k, n), "both files together": slice(0, n)}
    pre = "The repository ships two monthly CSVs (2026-07-31 and 2026-08-31) and the default load joins them. Rows were assigned to a file by the gap in collected_at. "
    ss = ["August snapshot", "whole dataset (both files)"]

    def per(fn):
        return "; ".join(f"{name}: {fn({c: v[s] for c, v in d.items()})}" for name, s in snap.items()) + "."

    day = lambda x: str(x)[:10]  # noqa: E731
    ev(88, pre + per(lambda q: f"{len(q['source_cik']):,} rows"), ss)
    extra(88, "The local table joins two monthly snapshots; the card describes the 2026-08-31 one.")
    ev(89, pre + per(lambda q: f"{len(set(q['source_cik'])):,} distinct source_cik, {sum(bool(x) for x in q['related_ticker']):,} rows with a related_ticker"), ss)
    ev(90, pre + per(lambda q: f"filing_date {day(min(q['filing_date']))} to {day(max(q['filing_date']))}"), ss)
    ev(92, per(lambda q: f"{sum(bool(re.fullmatch(r'[0-9]{10}', x)) for x in q['source_cik']):,} of {len(q['source_cik']):,} source_cik values are exactly 10 digits"), ss)
    ev(93, per(lambda q: f"relation_type {counts(q['relation_type'])}"), ss)
    ev(95, pre + per(lambda q: f"{sum(not x for x in q['related_ticker']):,} of {len(q['related_ticker']):,} rows have an empty related_ticker ({sum(x is None for x in q['related_ticker'])} stored as null)"), ss)

    def both_sides(q):
        e = {(x, y) for x, y in zip(q["source_ticker"], q["related_ticker"]) if x and y}
        return sum((y, x) in e for x, y in e if x < y)

    ev(96, pre + per(lambda q: f"{both_sides(q)} ticker pairs appear in both directions, {len(q['source_cik']) - len(set(zip(q['source_cik'], q['related_name'], q['relation_type']))):,} repeats of the same filer, counterparty name and relation"), ss)
    ev(97, pre + per(lambda q: f"{len(set(q['related_name'])):,} distinct related_name in {len(q['related_name']):,} rows"), ss)
    ev(98, pre + "Counting filing_date on or after 2024-08-31, two years before the date in the card: " + per(lambda q: f"{sum(day(x) >= '2024-08-31' for x in q['filing_date']):,} of {len(q['filing_date']):,} rows"), ss)
    ev(220, f"filing_date is stored locally as {schema.field('filing_date').type}, with {sum(x is None for x in d['filing_date'])} missing. The source file is a CSV, which carries no column types.")
    extra(220, "The script's type test had no case for timestamps and recorded the column as text.")
    iso = sum(bool(re.fullmatch(r"\d{4}-\d\d-\d\dT\d\d:\d\d:\d\d(\.\d+)?\+00:00", x)) for x in d["collected_at"])
    ev(222, f"collected_at is stored locally as {schema.field('collected_at').type}. {iso:,} of {n:,} values are ISO-8601 with a +00:00 offset, e.g. {d['collected_at'][0]}. The source file is a CSV, which carries no column types.")
    extra(222, "Whether ISO-8601 text in a CSV satisfies a documented type of 'datetime' needs a human reading.")

    d, n, _ = load("ddzyx__european-football-matches-top5")
    agree = sum(("H" if h > a else "A" if a > h else "D") == r for h, a, r in zip(d["fulltime_home_goals"], d["fulltime_away_goals"], d["result"]))
    ev(101, f"{n} rows. result: {counts(d['result'])}. The code agrees with the full-time score (H home win, D draw, A away win) in {agree} rows. The register note calls the descriptions corrupted, but they are readable in the current quote.")
    utc = re.compile(r"\d{4}-\d\d-\d\dT\d\d:\d\d:\d\d(\+00:00|Z)")
    ev(102, f"{sum(bool(utc.fullmatch(x)) for x in d['date'])} of {n} date values are ISO-8601 with a UTC offset, e.g. {d['date'][0]}.")

    d, n, _ = load("nezahatkorkmaz__heart-disease-dataset")
    ev(104, f"The table has {n} rows. The quote says '~300 patients'.")

    def formula(col, fn, inputs):
        bad = skip = 0
        blank = 0
        for i in range(n):
            if any(d[c][i] is None for c in inputs):
                skip += 1
                blank += d[col][i] is None
            elif d[col][i] is None or abs(d[col][i] - fn(*(d[c][i] for c in inputs))) > 1e-6:
                bad += 1
        return f"{n - skip} rows recomputed with tolerance 1e-6: {bad} differ." + (f" {skip} rows have a missing input; {col} is empty in {blank} of them." if skip else "")

    ev(107, formula("risk_score", lambda a, c, t: a * c / 1000 + t / 100, ("age", "chol", "trestbps")))
    ev(108, formula("symptom_severity", lambda c, o: c * o, ("cp", "oldpeak")))
    ev(109, formula("risk_factor", lambda c, o, t: c * o * t, ("cp", "oldpeak", "thal")))
    ev(110, f"missing_values: {counts(d['missing_values'])}. Nulls: ca {sum(x is None for x in d['ca'])}, thal {sum(x is None for x in d['thal'])}. Rows where the counter differs from the nulls in ca and thal: {sum(m != (c is None) + (t is None) for m, c, t in zip(d['missing_values'], d['ca'], d['thal']))}.")
    ev(111, f"ca: {counts(d['ca'])}. The quote itself does not state a 0 to 3 range; that comes from the register's expected value.")
    ev(112, f"num: {counts(d['num'])}.")
    ev(113, f"cholesterol_level: {counts(d['cholesterol_level'])}.")
    ages = [x for x, g in zip(d["age"], d["age_group"]) if g is None]
    ev(114, f"age_group: {counts(d['age_group'])}. The empty age_group rows have age {ages}.")

    d, n, _ = load("affnanation__medical-insurance-charges-dataset")
    for num, col in ((117, "sex"), (118, "smoker"), (119, "region")):
        ev(num, f"{n:,} rows. {col}: {counts(d[col])}.")

    n = load("khoaguin__pima-indians-diabetes-database")[1]
    pm = f"At the pinned revision the repository holds one data file, diabetes.csv, with {n} rows in a single train split. It has no mock or private files and no other splits."
    ps = ["named files", "whole dataset"]
    ev(122, pm, ps)
    extra(122, "The quote is about mock files that are not in the repository; the provisional label compared it with diabetes.csv.")
    ev(123, pm, ps)


def draw_sample():
    """The blind check: 40 random claims from those in neither the queue nor the extra list."""
    rest = sorted(set(CLAIMS) - set(QUEUE) - set(EXTRA))
    return sorted(random.Random(SAMPLE_SEED).sample(rest, SAMPLE_SIZE))


def draw_second(items):
    """The claims a second person judges too: 30 at random from everything judged except corrections."""
    pool = sorted(i["item_id"] for i in items if i["kind"] in ("flagged", "extra", "sample"))
    return sorted(random.Random(SECOND_SEED).sample(pool, SECOND_SIZE))


# Descriptions that state a calculation, so the reviewer can see whether it holds.
HEART_FORMULAS = {
    "risk_score": ("age * chol / 1000 + trestbps / 100", lambda r: r["age"] * r["chol"] / 1000 + r["trestbps"] / 100),
    "symptom_severity": ("cp * oldpeak", lambda r: r["cp"] * r["oldpeak"]),
    "log_chol": ("natural log of chol", lambda r: math.log(r["chol"])),
    "missing_values": ("nulls in ca and thal", lambda r: (r["ca"] is None) + (r["thal"] is None)),
    "log_thalach_chol": ("natural log of thalach * chol", lambda r: math.log(r["thalach"] * r["chol"])),
    "log_thalach_chol (2)": ("log(thalach + 1) / log(chol + 1)", lambda r: math.log(r["thalach"] + 1) / math.log(r["chol"] + 1)),
    "thalach_chol_diff": ("thalach - chol", lambda r: r["thalach"] - r["chol"]),
    "age_trestbps_effect": ("age * trestbps", lambda r: r["age"] * r["trestbps"]),
    "chol_risk_ratio": ("chol / risk_score", lambda r: r["chol"] / r["risk_score"]),
    "chol_risk_ratio (2)": ("chol / (risk_score + 1)", lambda r: r["chol"] / (r["risk_score"] + 1)),
}


def rest_evidence(claim, d, n):
    """Measurements for the few claims outside the sample that are about values, not columns."""
    if claim in ("CLM-0025", "CLM-0027"):
        v = [x for x in d["arr_delay"] if x is not None]
        return f"{n:,} rows. arr_delay is missing in {n - len(v)} rows. Range {min(v):g} to {max(v):g}; {sum(x < -100 or x > 300 for x in v)} values are below -100 or above 300."
    if claim == "CLM-0026":
        return f"{n:,} rows, {n - len(set(zip(*d.values())))} exact repeats of another row."
    if claim in ("CLM-0029", "CLM-0062"):
        v = d["fl_date" if claim == "CLM-0029" else "date"]
        return f"{'fl_date' if claim == 'CLM-0029' else 'date'} runs from {min(v)} to {max(v)}, {len(set(v)):,} distinct dates."
    if claim == "CLM-0032":
        pairs = [(a, b) for a, b in zip(d["dep_delay"], d["arr_delay"]) if a is not None and b is not None]
        kept = [(a, b) for a, b in pairs if -100 <= b <= 300]
        return f"Correlation of dep_delay and arr_delay: {pearson(pairs):.3f} over {len(pairs):,} rows, {pearson(kept):.3f} over the {len(kept):,} rows with arr_delay from -100 to 300. The card analysed 100,000 rows; the shipped file has {n:,}."
    if claim == "CLM-0094":
        return f"filing_date is missing in {sum(x is None for x in d['filing_date'])} of {n:,} rows (both monthly files together)."
    return ""


def pearson(pairs):
    k = len(pairs)
    mx, my = sum(a for a, _ in pairs) / k, sum(b for _, b in pairs) / k
    sxy = sum((a - mx) * (b - my) for a, b in pairs)
    return sxy / math.sqrt(sum((a - mx) ** 2 for a, _ in pairs) * sum((b - my) ** 2 for _, b in pairs))


def sample_evidence(claim):
    c = CLAIMS[claim]
    slug = c["dataset"].replace("/", "__")
    splits = sorted(x.name for x in (RAW / slug).iterdir() if x.is_dir())
    parts = [load(slug, x) for x in splits]
    d = {k: [v for p in parts for v in p[0][k]] for k in parts[0][0]}
    n, schema = len(next(iter(d.values()))), parts[0][2]
    if c["claim_type"] == "row count":
        return f"{n:,} rows in the local copy ({', '.join(splits)})."
    special = rest_evidence(claim, d, n)
    if special:
        return special
    if c["claim_type"] != "column presence/types":
        about = f"The local copy has {n:,} rows and these columns: {', '.join(d)}."
        if claim == "CLM-0056":
            about += f" {sum(y >= 2021 for y in d['Year']):,} rows have Year 2021 or later. No column says which rows were extrapolated."
        return "The quote is about the card, its source or how the data was made, not about a value in the table. " + about
    names = [x.strip() for x in c["referenced_column"].split(";") if x.strip()]
    if not names:
        return f"The local copy has {len(d)} columns: {', '.join(d)}."
    out = []
    for name in names:
        if name not in d:
            out.append(f"There is no column {name}. Columns: {', '.join(d)}.")
            continue
        v = [x for x in d[name] if x is not None]
        text = f"{name} is present, stored as {schema.field(name).type}, {n - len(v)} missing of {n:,}. "
        if isinstance(v[0], str):
            k = Counter(v)
            text += f"{len(k):,} distinct values" + (f": {counts(v)}." if len(k) <= 8 else f", e.g. {', '.join(repr(x) for x in list(k)[:3])}.")
        else:
            text += f"Range {min(v):g} to {max(v):g}, {len(set(v)):,} distinct values."
        tries = [HEART_FORMULAS[k] for k in (name, f"{name} (2)") if k in HEART_FORMULAS]
        for label, fn in tries if slug.startswith("nezahatkorkmaz") else []:
            rows = [{k: d[k][i] for k in d} for i in range(n)]
            bad = sum(r[name] is None or abs(r[name] - fn(r)) > 1e-6 for r in rows)
            text += f" Recomputed as {label}: {bad} of {n} rows differ."
        if name == "avg_chol_by_age_group":
            g = defaultdict(list)
            for a, x in zip(d["age_group"], d["chol"]):
                g[a].append(x)
            bad = sum(a is not None and (x is None or abs(x - sum(g[a]) / len(g[a])) > 1e-6) for a, x in zip(d["age_group"], d[name]))
            text += f" Recomputed as the mean chol of each age_group: {bad} of {n - d['age_group'].count(None)} rows with an age_group differ."
        out.append(text)
    return " ".join(out)


def item(kind, claim, **more):
    c = CLAIMS[claim]
    ds = c["dataset"]
    return {"item_id": (more.pop("item_id", None) or claim), "kind": kind, "claim_id": claim, "dataset": ds,
            "claim_type": c["claim_type"], "quote": c["quote"], "doc_location": c["doc_location"],
            "referenced_column": c["referenced_column"], "expected_value": c["expected_value"], "register_note": c["notes"],
            "card": f"pilot/cards/{ds.replace('/', '__')}.md",
            "updated": FILES_ADDED if claim in UPDATED and kind != "correction" else "",
            "source_url": f"https://huggingface.co/datasets/{ds}/blob/{REV[ds]}/README.md", **more}


def main():
    gather()
    assert not set(QUEUE) - set(EV), sorted(set(QUEUE) - set(EV))
    assert not set(EXTRA) & set(QUEUE)
    items = [item("flagged", c, evidence=EV[c], scopes=SCOPES.get(c, []), why="") for c in QUEUE]
    items += [item("extra", c, evidence=EV[c], scopes=SCOPES.get(c, []), why=EXTRA[c]) for c in sorted(EXTRA)]
    items += [item("sample", c, evidence=sample_evidence(c), scopes=[], why="") for c in draw_sample()]
    tokens = {"int", "int64", "float", "float64", "string", "integer", "enum", "date", "datetime"}
    col = [r for r in CLAIMS.values() if r["claim_type"] == "column presence/types"]
    typed = sum(r["expected_value"].strip().lower() in tokens for r in col)
    for r in CANDS:
        same = [x for x in col if x["dataset"] == r["dataset"]]
        prose = sum(x["expected_value"].strip().lower() not in tokens for x in same)
        items.append(item("correction", r["claim_id"], item_id=r["correction_id"], scopes=[], why=r["reason"],
                          evidence=f"Of {len(col)} column claims in the register, {typed} have a type such as 'float64' as expected_value and {len(col) - typed} have descriptive text. In this dataset, {prose} of {len(same)} column claims have descriptive text."))
    # Needed only if the blind check finds more than one wrong label.
    named = {i["claim_id"] for i in items if i["kind"] != "correction"}
    items += [item("rest", c, evidence=sample_evidence(c), scopes=[], why="") for c in sorted(set(CLAIMS) - named)]
    (HERE / "review-items.json").write_text(json.dumps(items, ensure_ascii=False, indent=1) + "\n", encoding="utf-8", newline="\n")
    data = json.dumps(items, ensure_ascii=False).replace("</", "<\\/")
    html = (HERE / "review.template.html").read_text(encoding="utf-8").replace("/*ITEMS*/[]", data)
    html = html.replace("/*SECOND*/[]", json.dumps(draw_second(items)))
    (HERE / "review.html").write_text(html, encoding="utf-8", newline="\n")
    print(Counter(i["kind"] for i in items))


if __name__ == "__main__":
    main()
