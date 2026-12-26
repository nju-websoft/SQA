# SQA historical predictions and scores

[Manuscripts](papers/README.md) · [Table index](tables.tsv) · [Figure index](figures.tsv)

This archive contains the surviving predictions, scores and timing summaries for three earlier drafts of *SQA: SPARQL Query Annotating with Question-Answer Pairs*. We exported selected fields and removed identifying information.

| Draft | Tables indexed | Coverage |
|---|---|---|
| [June 2024](papers/ARR_2024_06_public.pdf) | 1–4 | Dataset sizes, downstream question answering, automatic annotation, ablations and two LSQ-A statistics in the text |
| [December 2024](papers/ARR_2024_12_public.pdf) | 1–3 | Manual study, downstream question answering and automatic Suite F1 |
| [February 2025](papers/ARR_2025_02_public.pdf) | 1–4 | Manual study, automatic TSS, downstream question answering and the appendix comparison |

## Check the archive offline

From the repository root, run the following with Python 3.10 or later. Only the standard library is required.

```sh
python3 history/verify.py
```

The script checks file hashes, manuscript references, the two sets of manual scores and the figure summaries. It recomputes **153** of the **169** indexed entries from saved scores, flags or time totals. For the remaining 13 counts and three screenshot entries it checks transcription only. It makes no network requests and does not execute queries or train models.

**A passing check includes 11 known differences.** Nine positions disagree with their available records. Two other positions report the same GrailQA result (69.5%) for which the run is missing. For those two rows the script aggregates a different, explicitly marked comparison run. Repeated entries across drafts account for seven distinct discrepancies in total. Filter [tables.tsv](tables.tsv) by `mismatch` or `missing_run` to inspect those entries.

## Trace one table entry

In [tables.tsv](tables.tsv), select `version`, `table`, `group` and `metric` together. Follow `file` relative to this directory. Several entries can use the same file. The index preserves the printed units, the number of stored scores (`stored_n`), the `denominator` and the aggregation `rule`. Blank fields indicate unavailable or inapplicable values.

For example, run the following Python code from `history/` to inspect CWQ QGG-A in February Table 2.

```python
import csv
import gzip
import json
from statistics import mean

with open("tables.tsv", encoding="utf-8") as f:
    rows = csv.DictReader(f, delimiter="\t")
    cell = next(r for r in rows if (r["version"], r["table"], r["group"], r["metric"])
                == ("2025-02", "2", "cwq/QGG-A", "A.TSS"))
with gzip.open(cell["file"], "rt", encoding="utf-8") as f:
    scores = [json.loads(line)[cell["field"]] for line in f]
print(cell["reported"], round(float(cell["archive_summary"]), 6),
      round(mean(scores), 6), len(scores))
```

The output is `0.076 0.076026 0.038026 1000`. The four numbers are the printed value (`reported`), saved header (`archive_summary`), per-question mean (`reaggregated`) and number of records.

### What each status means

| `status` | Evidence |
|---|---|
| `row_match` | The aggregate of stored scores matches the printed value at the draft's precision. |
| `derived_match` | Scores calculated later from historical Pangu predictions give the printed value. |
| `time_total_match` | Total seconds divided by the number of valid times gives the printed mean. |
| `inferred_match` | A reconstruction based on shared Freebase entity IDs matches the LSQ-A statistic. |
| `cross_draft_match` | June records give the December value. The exact December input is unconfirmed. |
| `earlier_metric_match` | December Suite F1 gives the February A.TSS value after rescaling. |
| `count_only`, `summary_only` | Only a count or a score transcribed from a screenshot can be checked here. |
| `mismatch` | The aggregate from the available records differs at the printed precision. |
| `missing_run` | The linked file provides a comparison only. The run behind the reported value is missing. |

## What the files contain

The 64 compressed JSON Lines files contain 110,105 records across methods and questions. Each file contains at most one row per question. Different runs can cover the same questions. Scores in these files are on a 0–1 scale. A null query preserves a missing prediction.

- **[Manual study](data/manual/)** covers four model settings. `case` is a replacement question number shared across settings. The scoring record contains `ledger_query`, `suite_f1` and `ted`. The assignment record contains `issued_suite_f1` and `issued_ted`. If `issued_query` is absent, the query text matches `ledger_query`. A logged choice may appear in `top1_query`. Only group counts and totals are available for timing.
- **[Automatic annotation](data/automatic/)** covers 47 runs. `qid` is a benchmark ID. June files contain a SPARQL query or an S-expression. December QuAD files retain ordered `candidates` and a zero-based `top1_index` where logged. February files retain the `sparql` stored with TSS. If that field is empty, `candidate` can supply an earlier prediction. The LSQ-A statistic `shared_mid` checks for a shared Freebase entity ID among queries with answer F1 equal to one.
- **[Downstream question answering](data/kbqa/)** covers 13 runs. `logical_form` holds the prediction. A nonempty answer list with no logical form appears in `answer_only`. Failed CWQ predictions contribute zero over all 3,531 questions. Depending on the stored score vector, `stored_n` may exclude failures. The June GrailQA test set has hidden labels, so its F1 values are available only as summaries.
- **[Figures](figures.tsv)** use grouped counts for February Figure 4 and aggregate image comparisons for December and February Figure 5. For the scatter plots, the candidate samples use the issued scores with zero for the no-suggestion condition. The two counts measure plot pixels and candidate point centers without a match within 22 pixels.

## Optional KBQA answer lists

The complete answer arrays are separate from this repository. [assets.tsv](assets.tsv) records the optional file's name, size, digest and number of distinct lists. Each `answer_id` is a one-based line number in the decompressed file. Identical lists share a line. `answer_count` records the length. Failed predictions have no pointer. If you have the file, run this command from the repository root.

```sh
python3 history/verify.py --answers /path/to/sqa-kbqa-answers.jsonl.xz
```

## Privacy and limits

We excluded annotator identities, assignment order, individual times, comments, human submissions, prompts, logs, local paths, question texts, gold data, training material and model weights. Model queries retain public knowledge-graph identifiers and some literals. In six LSQ-A files, **670 rows** have `redacted: true`. We replaced long quoted literals (over 65 characters, except Wikipedia keys) and URLs outside the allowed schema namespaces with `__OMITTED_LITERAL__` or `__OMITTED_URL__`. Their historical scores remain available. The redacted queries cannot be replayed verbatim.
