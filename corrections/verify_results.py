"""Rebuild the numerical tables in RESULTS.md and the paired check in README.md.

Run in the SQA environment with the released data/ directory at repository root.
No endpoint, model calls, or changes to the archived results are required.
"""
import argparse
import csv
import gzip
import json
import logging
import math
import os
import re
import sys
from collections import defaultdict
from pathlib import Path
from statistics import mean

HERE = Path(__file__).resolve().parent
ROOT = HERE.parent
DATA = ROOT / "data"
MANUAL = DATA / "output/manual_annotation_experiment/annotation_analysis"


def check(ok, message):
    if not ok:
        raise ValueError(message)


def read(path):
    return json.loads(path.read_bytes())


def table(header, rows):
    def line(values):
        check(len(values) == len(header), values)
        return "| " + " | ".join(map(str, values)) + " |"
    return "\n".join([line(header), line(["---"] + ["---:"] * (len(header) - 1)),
                      *(line(row) for row in rows)])


def paired(groups, rows):
    # The public SPARQL determines the star filter. Only the narrower filter
    # requires the action flags extracted from the historical QueryAgent runs.
    with (HERE / "queryagent_select_star.tsv").open(encoding="utf-8") as f:
        flags = list(csv.DictReader(f, delimiter="\t"))
    keys = {(f["setting"], f["qid"]) for f in flags}
    check(len(keys) == len(flags) == 176, "duplicate or missing trace flags")
    check(all(f["last_action_is_execute"] in ("0", "1") and 1 <= int(f["logged_actions"]) <= 7
              and (f["last_action_is_execute"] == "1" or f["logged_actions"] == "7")
              for f in flags), "invalid trace flag or length")
    log = (MANUAL / "evaluation.log").read_text(encoding="utf-8").rsplit("Phase 1: TSS Method 3", 1)[1]
    errors = {int(i): msg for i, msg in re.findall(r"\[(\d+)\] TSS eval error: (.*)", log)}
    check(len(errors) == 176 and sum("projections[0]: *" in v for v in errors.values()) == 172,
          "unexpected scoring log")
    check(all(rows[i]["test_suite"] == 0 for i in errors), "nonzero score on exception")
    result = []
    stars = set()
    for tag, label, n_star, n_exec, n_empty in [
        ("linked", "Default", 109, 6, 70), ("golden", "+g", 67, 12, 58)
    ]:
        quad, agent = (groups[m + " " + tag.upper()] for m in ("QUAD", "QUERYAGENT"))
        star = {q for q, i in agent.items()
                if re.match(r"\s*SELECT\s+\*", rows[i]["simulated_LF"]["sparql"], re.I)}
        stars.update(agent[q] for q in star)
        check(len(star) == n_star and star == {q for s, q in keys if s == tag}, tag)
        explicit = {f["qid"] for f in flags if f["setting"] == tag and f["last_action_is_execute"] == "1"}
        check(len(explicit) == n_exec, tag)
        empty = [i for i in quad.values() if not rows[i]["simulated_LF"].get("sparql")]
        check(len(empty) == n_empty and all(rows[i]["test_suite"] == 0 for i in empty), tag)
        for name, excluded in [("None", set()), ("Star with `execute()`", explicit),
                               ("All `SELECT *`", star), ("TSS exceptions", {q for q, i in agent.items() if i in errors})]:
            keep = sorted(agent.keys() - excluded)
            t, u, d, e = [mean(rows[g[q]][field] for q in keep)
                          for field in ("test_suite", "TED") for g in (quad, agent)]
            result.append([label, name, len(keep), f"{t:.3f} / {u:.3f}", f"{t-u:+.3f}", f"{d:.3f} / {e:.3f}"])
    check(len(stars.intersection(errors)) == 174, "star and exception overlap")
    check(all(rows[i]["test_suite"] == 0 and rows[i]["TED"] == 1 for i in stars), "star scores")
    return table(["Setting", "Pairs excluded", "Pairs kept", "Method 3 ↑", "Gap", "TED ↓"], result)


def manual_tables():
    from scripts import manual_annotation_evaluation as manual
    from scripts import recompute_annotation_metrics as alternate

    rows = read(MANUAL / "annotation_result_with_metric_reproduce.json")
    original = read(MANUAL / "annotation_result_with_metric_original.json")
    check(len(rows) == len(original) == 1000, "assignment count")
    groups = defaultdict(dict)
    for i, r in enumerate(rows):
        check(all(r[k] == original[i][k] for k in ("type", "qid", "simulated_LF", "annota", "time")),
              f"assignment changed at row {i}")
        groups[r["type"]][str(r["qid"])] = i
    check(set(groups) == set(manual.METHOD_MAP) and len(groups["ONLYLINK"]) == 200
          and all(g.keys() == groups["ONLYLINK"].keys() for g in groups.values()), "unpaired IDs")
    logger = logging.getLogger("verification")
    logger.setLevel(logging.ERROR)
    lc2 = alternate.compute_ted(rows, logger)
    req = manual.recompute_ted(rows, logger)
    check(all(abs(lc2[i] - r["TED"]) < 1e-8 for i, r in enumerate(rows)), "LC2 TED differs")
    print("TED rows differing between entry points:", sum(abs(req[i] - lc2[i]) > 1e-8 for i in lc2))
    times = defaultdict(list)
    for r in manual.filter_by_individual_parse(rows):
        times[r["type"]].append(r["time"])
    t1 = []
    for tag, name in manual.METHOD_MAP.items():
        ids = groups[tag].values()
        scores = [f"{mean(rows[i]['test_suite'] for i in ids):.3f}",
                  f"{mean(lc2[i] for i in ids):.3f}", f"{mean(req[i] for i in ids):.3f}"]
        if tag == "ONLYLINK":
            name, scores = "No suggestion", ["—"] * 3
        t1.append([name.replace("_{+g}", "+g"), *scores, len(times[tag]), f"{mean(times[tag]):.1f}"])
    yield "assignments", table(["Suggestion", "Method 3 ↑", "TED (LC2) ↓", "TED (REQUMA) ↓",
                                "Valid times", "Mean seconds"], t1)
    yield "paired", paired(groups, rows)

    valid = manual.filter_valid_by_qid(rows)
    timed = [(manual.get_annotation_hop(r), manual.get_number_of_hop(r["golden_sparql_query"]), r)
             for r in valid if manual.get_annotation_hop(r) > 0]
    check(len(valid) == 880 and len(timed) == 859 and all(g > 0 for _, g, _ in timed), "hop sample")
    check(sum(min(h, 4) != min(g, 4) for h, g, _ in timed) == 289, "hop changes")
    for field, bins in [("test_suite", manual.TSS_BINS), ("TED", manual.TED_BINS)]:
        t2 = []
        for source, index in [("Script", 0), ("Gold", 1)]:
            for h in range(1, 5):
                row = [source, h if h < 4 else ">3"]
                for _, inside in bins:
                    seconds = [item[2]["time"] for item in timed
                               if min(item[index], 4) == h and inside(item[2][field])]
                    row.append(f"{mean(seconds):.1f} ({len(seconds)})" if seconds else "—")
                t2.append(row)
        yield field, table(["Hop source", "Hops", *(b for b, _ in bins)], t2)

    figure = []
    source = None
    for suffix, label in [("original", "Earlier Suite F1"), ("reproduce", "June scores")]:
        sample = read(MANUAL / f"annotation_fp_fn_{suffix}.json")
        check(len(sample) == 313 and all(r["f1"] == 1 for r in sample)
              and sum(r["annotated"] == "positive" for r in sample) == 229, label)
        pairs = [(r["golden_sparql"], r["sparql"], r["annotated"]) for r in sample]
        check(len({(gold, pred) for gold, pred, _ in pairs}) == 311, "Figure 4 distinct query pairs")
        check(source is None or pairs == source, "Figure 4 records changed")
        source = pairs
        counts = []
        for field, cutoff in [("ts", 0.9), ("TED", 0.1), ("f1", 0.9)]:
            def accepted(v):
                return math.isclose(v, cutoff) or (v < cutoff if field == "TED" else v > cutoff)

            for positive in (True, False):
                counts.append(sum(accepted(r[field]) != positive for r in sample
                                  if (r["annotated"] == "positive") == positive))
        figure.append([label, *counts])
    yield "figure", table(["Scores", "Suite FN", "Suite FP", "TED FN", "TED FP", "Answer FN", "Answer FP"], figure)


def cwq_scores(folder, queries, missing):
    """Aggregate archived F1 and independently rescore the same predictions."""
    path, = folder.glob("*_gen_sexpr_results.json_new.json")
    records = read(path)
    archived = {r["qid"]: r for r in records}
    check(len(records) == len(archived) == len(queries) - missing
          and archived.keys() <= queries.keys(), f"{folder.name}: CWQ coverage")
    cached = read(path.with_name(path.stem + "_with_answers.json"))
    check(len(cached) == len(archived) and {r["qid"] for r in cached} == archived.keys(),
          f"{folder.name}: CWQ reference IDs")

    fresh = []
    changed = set()
    for row in cached:
        q = row["qid"]
        prediction = set(archived[q]["answer"])
        check(prediction == set(row["answer"]), f"{folder.name}: changed prediction for {q}")
        reference = set(row["gt_answer"])
        size = len(prediction) + len(reference)
        f1 = 2 * len(prediction & reference) / size if size else 1.0
        check(math.isclose(f1, row["f1"], abs_tol=1e-9), f"{folder.name}: cached F1 for {q}")
        fresh.append(f1)
        old = archived[q]["f1"]
        if not math.isclose(f1, old, abs_tol=1e-9):
            check(old == 1 and f1 == 0 and re.search(r"\bORDER\s+BY\b.*\bLIMIT\s+1\b", queries[q], re.I | re.S),
                  f"{folder.name}: unexpected CWQ difference for {q}")
            changed.add(q)

    # Missing predictions contribute zero to both full-test averages.
    def percent(values):
        return f"{100 * math.fsum(values) / len(queries):.1f}"

    return percent(r["f1"] for r in records), percent(fresh), changed


def downstream(ms_file):
    from scripts.kbqa_performance_evaluation import PanguGrailQAEvaluator, PanguWebQSPEvaluator

    pred = DATA / "output/kbqa_performance_experiment/method_prediction_results"
    gold = DATA / "original_dataset"
    cwq = {r["ID"]: r["sparql"] for r in read(gold / "ComplexWebQuestions_test.json")}
    grail = gold / "grailqa_v1.0_dev.json"
    check(len(cwq) == 3531 and len(read(grail)) == 6763, "KBQA denominators")
    evaluator = PanguGrailQAEvaluator()
    web = PanguWebQSPEvaluator()
    scores = defaultdict(list)
    differences = []
    for variant, method, missing in [("quad", "QuAD", 333), ("quadg", "QuAD_gold", 449)]:
        folder = pred / ("cwq_gmtkbqa_with_" + variant)
        archived, rescored, changed = cwq_scores(folder, cwq, missing)
        scores["cwq"].append(archived)
        scores["cwq_rescored"].append(rescored)
        differences.append(changed)
        path = pred / ("grailqa_pangu_with_" + variant) / "predictions_for_evaluation.json"
        scores["grailqa"].append(f"{100 * evaluator.evaluate(grail, path)['f1']:.1f}")
        path = pred / ("webqsp_pangu_with_" + variant) / "predictions_for_evaluation.json"
        data = web.evaluate(str(gold / "webqsp_test.json"), str(path))
        check(data["num_questions"] == 1639, "WebQSP denominator")
        # The ZIP has a different reference file. The history folder contains
        # per-question scores for the Microsoft references, not the references.
        history = ROOT / "history/data/kbqa/shared/webqsp/Pangu" / (method + ".jsonl.gz")
        with gzip.open(history, "rt", encoding="utf-8") as f:
            rows = [json.loads(line) for line in f]
        check(len(rows) == len({r["qid"] for r in rows}) == 1639, "WebQSP history")
        p, r, avg = [mean(row[key] for row in rows) for key in ("precision", "recall", "f1")]
        ms = {"avg_f1": avg, "f1_of_avg": 2 * p * r / (p + r)}
        if ms_file:
            rescored = web.evaluate(str(ms_file), str(path))
            check(rescored["num_questions"] == 1639 and
                  all(round(v, 4) == rescored[k] for k, v in ms.items()), "Microsoft reference mismatch")
        for label, result in [("Bundle", data), ("Microsoft", ms)]:
            scores[label].append(f"{100 * result['avg_f1']:.2f} / {100 * result['f1_of_avg']:.2f}")
    check(len(differences[0]) == 4 and differences[0] == differences[1],
          "CWQ rescoring must differ on the same four questions in both settings")
    return table(["Evaluation", "Questions", "QuAD", "QuAD+g"], [
        ["CWQ test (archived scores)", "3,531", *scores["cwq"]],
        ["CWQ test (released reference answers)", "3,531", *scores["cwq_rescored"]],
        ["GrailQA dev", "6,763", *scores["grailqa"]],
        ["WebQSP test (bundle)", "1,639", *scores["Bundle"]],
        ["WebQSP test (Microsoft)", "1,639", *scores["Microsoft"]]])


def score_rows(path):
    # QuAD archives are keyed by question ID. Others store a results list.
    raw = read(path)
    if "results" in raw:
        return raw["results"]
    return [r for r in raw.values() if isinstance(r, dict) and "qid" in r]


def automatic(ted_dir):
    base = DATA / "output/annotation_performance_experiment/annotation_analysis"
    names = {"qgg": "QGG+", "qgg_a": "QGG-A", "kbbinder": "KB-BINDER", "lsq": "LSQ-A",
             "queryagent": "QueryAgent", "quad_linked": "QuAD", "quad_golden": "QuAD+g"}
    values = {}
    changes = []
    for path in sorted((base / "tss_new").glob("*_tss.json")):
        if path.name.endswith("_metric_tss.json"):
            continue
        stem = path.name.removesuffix("_tss.json")
        dataset, key = stem.split("_", 1)
        method = names[{"qgg-a": "qgg_a", "quad_link": "quad_linked"}.get(key, key)]
        ts = score_rows(path)
        ted = score_rows(base / "ted_new" / (stem + "_edit_distance.json"))
        n = 999 if (dataset, method) == ("grailqa", "QueryAgent") else 1000
        check(len(ts) == len(ted) == len({str(r["qid"]) for r in ts} & {str(r["qid"]) for r in ted}) == n, stem)
        t = mean(r["test_suite_similarity"] for r in ts)
        # Released TED normalizes by the full sample even when a prediction is absent.
        d = math.fsum(r["TED"] for r in ted) / 1000
        values[dataset, method] = f"{t:.3f} / {d:.3f}"
        if ted_dir:
            fresh = score_rows(ted_dir / (stem + "_edit_distance.json"))
            saved = {str(r["qid"]): r["TED"] for r in ted}
            new = {str(r["qid"]): r["TED"] for r in fresh}
            check(len(fresh) == n and new.keys() == saved.keys(), stem)
            diff = sum(abs(saved[q] - new[q]) > 1e-8 for q in saved)
            if diff:
                changes.append([dataset, method, diff, f"{d:.3f}", f"{math.fsum(new.values())/1000:.3f}"])
    check(len(values) == 18, "Table 4 coverage")
    if ted_dir:
        yield "rerun", table(["Dataset", "Method", "Changed rows", "Archived TED", "Fresh TED"], changes)
    yield "automatic", table(["Method", "CWQ test", "GrailQA dev", "WebQSP test"], [
        [method, *(values.get((ds, method), "—") for ds in ("cwq", "grailqa", "webqsp"))]
        for method in names.values()])


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--webqsp-ms", type=Path, help="also rescore with Microsoft's WebQSP.test.json")
    parser.add_argument("--ted-dir", type=Path, help="also compare fresh Table 4 TED outputs to the archive")
    parser.add_argument("--print", action="store_true", help="print tables instead of checking Markdown")
    args = parser.parse_args()
    ms_file = args.webqsp_ms.resolve() if args.webqsp_ms else None
    ted_dir = args.ted_dir.resolve() if args.ted_dir else None
    os.chdir(ROOT)
    sys.path.insert(0, str(ROOT))
    tables = dict(manual_tables())
    tables["downstream"] = downstream(ms_file)
    tables.update(automatic(ted_dir))
    for name, block in tables.items():
        target = HERE / ("README.md" if name == "paired" else "RESULTS.md")
        if args.print:
            print(f"\n## {name}\n\n{block}")
        else:
            check(block in target.read_text(encoding="utf-8"), f"{name} differs from {target.name}\n{block}")
            print(f"Verified {name} in {target.name}")


if __name__ == "__main__":
    main()
