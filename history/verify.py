"""Verify the draft archive and reaggregate the released records offline."""
import argparse
import csv
import gzip
import hashlib
import json
import lzma
import math
from collections import Counter
from pathlib import Path

ROOT = Path(__file__).resolve().parent


def require(condition, info):
    if not condition:
        raise ValueError(info)


def read_table(name):
    with (ROOT / name).open(encoding="utf-8", newline="") as f:
        return list(csv.DictReader(f, delimiter="\t"))


def records(name):
    with gzip.open(ROOT / name, "rt", encoding="utf-8") as f:
        return [json.loads(line) for line in f]


def check_manifest():
    names = set()
    for line in (ROOT / "SHA256SUMS").read_text().splitlines():
        digest, filename = line.split("  ", 1)
        path = (ROOT / filename).resolve()
        require(ROOT in path.parents and filename not in names, filename)
        require(hashlib.sha256(path.read_bytes()).hexdigest() == digest, filename)
        names.add(filename)
    actual = {p.relative_to(ROOT).as_posix() for folder in ("data", "papers")
              for p in (ROOT / folder).rglob("*") if p.is_file()}
    listed = {s for s in names if s.startswith(("data/", "papers/"))}
    require(actual == listed, actual ^ listed)
    return {s for s in names if s.startswith("data/")}


def check_papers():
    sources = {row["version"]: row["sha256"] for row in read_table("versions.tsv")}
    copies = read_table("papers/manifest.tsv")
    require(len(copies) == len(sources) == 3, "draft count")
    require({r["version"] for r in copies} == set(sources), "draft versions")
    for row in copies:
        path = ROOT / "papers" / row["pdf"]
        require(row["source_sha256"] == sources[row["version"]], row)
        require(hashlib.sha256(path.read_bytes()).hexdigest() == row["sha256"], row)
    return sources.keys()


def check_manual():
    # Both sets of scores are stored in each record. Only the first pair
    # appears in the draft table index. Check the second pair independently.
    expected = {
        "QueryAgent": ("0.168", "0.720", "0.168", "0.720"),
        "QueryAgent_gold": ("0.366", "0.533", "0.366", "0.533"),
        "QuAD": ("0.336", "0.602", "0.345", "0.589"),
        "QuAD_gold": ("0.535", "0.451", "0.513", "0.460"),
    }
    fields = ("suite_f1", "ted", "issued_suite_f1", "issued_ted")
    for name, target in expected.items():
        rows = records(f"data/manual/{name}.jsonl.gz")
        require(len(rows) == 200 and {r["case"] for r in rows} == set(range(1, 201)), name)
        means = tuple(f"{math.fsum(r[k] for r in rows) / len(rows):.3f}" for k in fields)
        require(means == target, (name, means))
    times = read_table("data/manual/times.tsv")
    require(sum(int(row["valid"]) for row in times) == 980, "valid times")


def aggregate(cell, rows):
    rule, field = cell["rule"], cell["field"]
    n, den = int(cell["stored_n"]), int(cell["denominator"])
    if rule == "time_mean":
        method = cell["group"].split("/")[1]
        row, = [r for r in rows if r["method"] == method]
        require(n == den == int(row["valid"]), cell)
        return int(row["seconds"]) / den
    if rule == "success_sum_pct":
        require(len(rows) == den, cell)
        require(all(x["f1"] == 0 for x in rows if x.get("failed")), cell)
        rows = [x for x in rows if not x.get("failed")]
        require(n in (len(rows), den), cell)
    elif field == "shared_mid":
        rows = [x for x in rows if x["answer_f1"] == 1]
        require(len(rows) == n, cell)
    else:
        require(len(rows) == n, cell)
    vals = [x[field] for x in rows]
    require(den >= len(vals) > 0, cell)
    mean = math.fsum(vals) / den
    if rule == "mean":
        return mean
    if rule in ("pct", "success_sum_pct"):
        return 100 * mean
    if rule == "perfect_pct":
        return 100 * vals.count(1) / den
    if rule == "zero_pct":
        return 100 * vals.count(0) / den
    if rule == "harmonic_pct":
        recall = math.fsum(x["recall"] for x in rows) / den
        return 200 * mean * recall / (mean + recall)
    raise ValueError(rule)


def check_figures():
    labels = read_table("data/manual/labels.tsv")
    require(sum(int(x["count"]) for x in labels) == 313, "label rows")
    changes = Counter()
    for x in labels:
        if x["early"] != x["later"]:
            changes[x["early"], x["later"]] += int(x["count"])
    require(changes == {("1", "0"): 8, ("0", "1"): 3}, changes)
    for k, expected in (("early", 234), ("later", 229)):
        require(sum(int(x[k]) * int(x["count"]) for x in labels) == expected, k)
    for row in read_table("data/manual/thresholds.tsv"):
        for k, name in (("suite", "suite_f1"), ("ted", "ted"), ("answer", "answer_f1")):
            totals = Counter()
            t = float(row["tau"])
            for x in labels:
                v = float(x[name])
                passed = (v <= 1 - t or math.isclose(v, 1 - t)) if k == "ted" else (v >= t or math.isclose(v, t))
                if (x["later"] == "1") != passed:
                    totals["FP" if passed else "FN"] += int(x["count"])
            for label in ("FN", "FP"):
                require(totals[label] == int(row[k + "_" + label]), row)
    figures = read_table("figures.tsv")
    scatter = read_table("data/manual/scatter.tsv")
    for r in figures:
        if r["figure"] == "5":
            best = min((x for x in scatter if x["version"] == r["version"]),
                       key=lambda x: int(x["uncovered_pixels"]) + int(x["distant_centers"]))
            require(best["n"] == r["n"], r)
    return {f for r in figures for f in r["files"].split()}


def verify(asset=None):
    payload = check_manifest()
    versions = check_papers()
    check_manual()
    used = check_figures()
    tables = read_table("tables.tsv")
    keys = {(r["version"], r["table"], r["group"], r["metric"]) for r in tables}
    require(len(keys) == len(tables), "duplicate table entry")
    counts = Counter()
    checks = {}
    for filename in sorted({x["file"] for x in tables}):
        if filename:
            used.add(filename)
            rows = records(filename) if filename.endswith(".gz") else read_table(filename)
            key = "case" if "case" in rows[0] else "qid" if "qid" in rows[0] else "method"
            require(len({x[key] for x in rows}) == len(rows), filename)
            if filename.startswith("data/kbqa/"):
                for x in rows:
                    if "answer_id" not in x:
                        require(x["failed"], x["qid"])
                        continue
                    i = x["answer_id"]
                    ref = (x["answer_count"], x.get("answer_only"))
                    if i in checks:
                        require(checks[i][0] == ref[0], i)
                    if i not in checks or ref[1]:
                        checks[i] = ref
        for r in (x for x in tables if x["file"] == filename):
            require(r["version"] in versions, r)
            digits = len(r["reported"].partition(".")[2])
            if r["rule"] in ("count", "screenshot"):
                require(not r["reaggregated"], r)
                value = float(r["archive_summary"])
                counts["summary"] += 1
            else:
                require(filename, r)
                value = aggregate(r, rows)
                require(math.isclose(value, float(r["reaggregated"]), abs_tol=1e-9), r)
                counts["reaggregated"] += 1
            differs = f"{value:.{digits}f}" != r["reported"]
            require(differs == (r["status"] in ("mismatch", "missing_run")), r)
            if differs:
                counts[r["status"]] += 1
    require(used == payload, used ^ payload)
    require(counts == dict(summary=16, reaggregated=153, mismatch=9, missing_run=2), counts)
    a, = read_table("assets.tsv")
    require(set(checks) == set(range(1, int(a["unique_lists"]) + 1)), "answer references")
    print("Checksums, draft references, manual scores and figure summaries passed.")
    print("153 entries reaggregated: 142 matches, 9 mismatches, 2 comparisons for a missing run.")
    print("16 entries checked for transcription only.")
    if asset:
        require(hashlib.sha256(asset.read_bytes()).hexdigest() == a["sha256"], asset.name)
        with lzma.open(asset, "rt", encoding="utf-8") as f:
            for i, line in enumerate(f, 1):
                answers = json.loads(line)
                count, expected = checks.pop(i)
                require(len(answers) == count and (expected is None or answers == expected), i)
        require(not checks, "incomplete answer archive")
        print("All optional answer references and lengths checked.")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--answers", type=Path, help="Path to the optional answer archive")
    verify(parser.parse_args().answers)
