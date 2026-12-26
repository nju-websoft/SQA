# Results from the released SQA data

[ESWC corrections](README.md) · [Historical results](conference_crosswalk.tsv) · [Verification instructions](#verification)

These tables use the June 2026 evaluation files and the original annotation times. The [historical comparison](README.md) uses the earlier Suite F1 scores for Tables 1–2. We kept the assigned queries and times fixed when comparing the two evaluations.

| Experiment | What can be checked offline | What would require additional evidence or execution |
| --- | --- | --- |
| Table 1 · ReQuMA | Mean times, stored Method 3 scores and both TED implementations | New test cases and query executions require Wikidata. The explicit `execute()` subset uses [additional run metadata](queryagent_select_star.tsv). |
| Table 2 and Figures 3–4 | Time bins, hop counts, sample sizes and error counts from saved records | Regenerating the suite scores requires Wikidata. Figure 4 has separate inputs. |
| Table 3 · KBQA | CWQ stored F1 and rescoring with released reference answers, GrailQA and WebQSP predictions, and both WebQSP aggregation rules | A fresh CWQ query evaluation requires Freebase. Rescoring against the Microsoft references needs a separate file. |
| Table 4 · Freebase | All 36 archived means and a separate TED recomputation | Recomputing Method 1 requires a Freebase endpoint and depends on its settings. |

## Table 1 · Manual annotation

Each quality score averages all 200 assignments in its group. Times use individually valid annotations. Method 3 and LC2 TED come from `annotation_result_with_metric_reproduce.json`. We also recomputed TED on the same suggestions using both public entry points.

| Suggestion | Method 3 ↑ | TED (LC2) ↓ | TED (REQUMA) ↓ | Valid times | Mean seconds |
| --- | ---: | ---: | ---: | ---: | ---: |
| No suggestion | — | — | — | 193 | 112.1 |
| QueryAgent | 0.172 | 0.718 | 0.741 | 194 | 92.1 |
| QueryAgent+g | 0.367 | 0.533 | 0.566 | 195 | 75.8 |
| QuAD | 0.290 | 0.593 | 0.627 | 199 | 72.0 |
| QuAD+g | 0.510 | 0.449 | 0.491 | 199 | 52.2 |

The [LC2 entry](../scripts/recompute_annotation_metrics.py#L175-L214) reproduced all 1,000 stored TED scores. The [REQUMA entry](../scripts/manual_annotation_evaluation.py#L173-L205) differed on 448 rows. The two routes handle `DISTINCT` differently. Both assign TED = 1 to empty suggestions, queries beginning with `SELECT *` and scoring exceptions. Matching the stored scores includes reproducing these fallback values. See the [paired sensitivity analysis](README.md#queryagent-on-wikidata) for how those cases affect the comparison.

## Table 2 · Annotation time by hop count and score

Each cell gives mean seconds and the number of assignments in parentheses. The [released script](../scripts/manual_annotation_evaluation.py#L292-L325) excludes abandoned questions across conditions, leaving 880 assignments for Figure 3. It can count hops for 859 of them. We used these same 859 for both groupings. Counting hops in the gold query moved 289 assignments between the four groups.

### Method 3

| Hop source | Hops | 0 | (0,0.25] | (0.25,0.75] | (0.75,1] |
| --- | ---: | ---: | ---: | ---: | ---: |
| Script | 1 | 65.0 (270) | 45.1 (22) | 27.7 (9) | 15.0 (114) |
| Script | 2 | 92.7 (106) | 24.3 (19) | 61.9 (7) | 18.5 (74) |
| Script | 3 | 149.1 (65) | 77.3 (22) | 60.5 (11) | 23.1 (24) |
| Script | >3 | 210.2 (67) | 171.6 (16) | 109.5 (13) | 18.0 (20) |
| Gold | 1 | 66.8 (237) | 30.1 (34) | 10.0 (5) | 17.2 (178) |
| Gold | 2 | 113.7 (127) | 88.4 (9) | 48.2 (9) | 15.3 (35) |
| Gold | 3 | 128.4 (82) | 88.8 (20) | 85.2 (19) | 24.4 (13) |
| Gold | >3 | 167.0 (62) | 144.1 (16) | 95.6 (7) | 13.2 (6) |

### TED

| Hop source | Hops | 1 | [0.75,1) | [0.25,0.75) | [0,0.25) |
| --- | ---: | ---: | ---: | ---: | ---: |
| Script | 1 | 67.1 (232) | 31.9 (7) | 49.8 (53) | 16.9 (123) |
| Script | 2 | 96.6 (93) | 9.0 (1) | 36.7 (42) | 22.2 (70) |
| Script | 3 | 151.2 (59) | 53.7 (3) | 74.8 (40) | 26.9 (20) |
| Script | >3 | 209.8 (56) | 150.6 (5) | 165.0 (35) | 16.9 (20) |
| Gold | 1 | 65.7 (193) | 54.5 (4) | 49.5 (67) | 19.7 (190) |
| Gold | 2 | 116.2 (121) | 21.0 (4) | 68.4 (22) | 17.0 (33) |
| Gold | 3 | 129.7 (75) | 80.0 (2) | 86.7 (48) | 21.3 (9) |
| Gold | >3 | 171.5 (51) | 114.0 (6) | 120.2 (33) | 12.0 (1) |

The lowest quality groups include controls, missing suggestions and scoring errors. Differences between bins describe associations. The groups contain different questions and some cells have only one observation.

### Figure 4 · Error counts at 0.90

We counted scores of at least 0.90 for Suite F1 and answer F1, and at most 0.10 for TED, as positive. Both files contain the same 313 examples, including 229 positive labels. Answer F1 was 1 by construction.

| Scores | Suite FN | Suite FP | TED FN | TED FP | Answer FN | Answer FP |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| Earlier Suite F1 | 16 | 13 | 22 | 0 | 0 | 84 |
| June scores | 16 | 9 | 21 | 0 | 0 | 84 |

The [plotting script](../scripts/manual_annotation_evaluation.py#L578-L595) reads `annotation_fp_fn_original.json` even when the scores for Tables 1–2 change. The second row uses `annotation_fp_fn_reproduce.json`. Neither row tests Equation (3).

## Table 3 · Downstream question answering

Scores are mean per-question F1 (%). For WebQSP each cell gives **mean F1 / harmonic mean of mean precision and mean recall**. The second number in the Microsoft row corresponds to the paper's aggregation.

| Evaluation | Questions | QuAD | QuAD+g |
| --- | ---: | ---: | ---: |
| CWQ test (archived scores) | 3,531 | 49.3 | 61.4 |
| CWQ test (released reference answers) | 3,531 | 49.1 | 61.3 |
| GrailQA dev | 6,763 | 70.9 | 72.6 |
| WebQSP test (bundle) | 1,639 | 71.40 / 73.79 | 72.31 / 75.17 |
| WebQSP test (Microsoft) | 1,639 | 71.74 / 74.09 | 72.66 / 75.48 |

- **CWQ.** Both rows cover all 3,531 questions. We assigned zero to the 333 missing predictions for QuAD and 449 for QuAD+g. The first aggregates archived F1 scores. The second recomputes answer-set F1 from the same predictions and the reference answers in `*_with_answers.json`. In both settings, F1 fell from 1 to 0 on the same four questions and stayed unchanged on all others. All four reference queries use `ORDER BY` with `LIMIT 1`. The ranking is unchanged. The [batch function](../scripts/kbqa_performance_evaluation.py#L1088-L1114) averages the available rows and gives 54.38% and 70.36%.
- **GrailQA.** We ran the [released evaluator](../scripts/kbqa_performance_evaluation.py#L649-L705) on dev. Both runs used dev for checkpoint selection under [different early stopping conditions](README.md#grailqa--development-set).
- **WebQSP.** The [evaluator](../scripts/kbqa_performance_evaluation.py#L292-L316) chooses the highest-F1 reference parse per question. The ZIP contains `webqsp_test.json`. The [archived scores](../history/data/kbqa/shared/webqsp/Pangu/) use Microsoft's `WebQSP.test.json`. We checked both reference files with the same predictions.

## Table 4 · Automatic annotation

Each cell reports **Method 1 TSS ↑ / TED ↓** from the per-question records in `tss_new` and `ted_new`. A dash indicates no reported result. We excluded the incomplete `tss_new_odbc` run. The June evaluation used `MaxReturnRows=200000`.

| Method | CWQ test | GrailQA dev | WebQSP test |
| --- | ---: | ---: | ---: |
| QGG+ | 0.142 / 0.431 | — | 0.618 / 0.191 |
| QGG-A | 0.039 / 0.568 | — | 0.686 / 0.187 |
| KB-BINDER | — | 0.429 / 0.407 | 0.312 / 0.466 |
| LSQ-A | 0.004 / 0.732 | 0.162 / 0.438 | 0.224 / 0.422 |
| QueryAgent | 0.060 / 0.644 | 0.530 / 0.275 | 0.566 / 0.252 |
| QuAD | 0.270 / 0.451 | 0.550 / 0.375 | 0.630 / 0.220 |
| QuAD+g | 0.423 / 0.355 | 0.715 / 0.188 | 0.747 / 0.135 |

Each sample contains 1,000 questions. QueryAgent has 999 GrailQA records. Its TSS mean uses 999, and the released TED calculation divides the sum by 1,000.

### Fresh TED check

With the same predictions and a new output directory, 9 of 17,999 scores differed by more than `1e-8`. All nine belong to LSQ-A. The other 15 means agree to three decimals.

| Dataset | Method | Changed rows | Archived TED | Fresh TED |
| --- | ---: | ---: | ---: | ---: |
| cwq | LSQ-A | 5 | 0.732 | 0.730 |
| grailqa | LSQ-A | 3 | 0.438 | 0.436 |
| webqsp | LSQ-A | 1 | 0.422 | 0.421 |

## Verification

Use the [repository environment](../README.md#environment-setup) and extract the [data ZIP](https://drive.google.com/file/d/1xnF1W7q05sglsWl6ddvBbBJyJgso4Cyg/view?usp=drive_link) into the repository root so that `data/output/` exists. See [source versions and checksums](PROVENANCE.md#offline-checks). Run from the repository root.

```bash
python corrections/verify_results.py
```

The [script](verify_results.py) checks the numerical tables and the [paired comparison](README.md#queryagent-on-wikidata) against the Markdown. The fresh TED comparison requires the optional `--ted-dir` input. It recalculates manual TED, rescores CWQ, GrailQA and WebQSP with the bundled references, and aggregates saved scores for the other results. It uses the archived per-question scores for the Microsoft row by default. Add `--print` to print the reconstructed tables. No model inference or live knowledge base is needed.

For the two additional checks, supply [Microsoft's WebQSP test file](https://www.microsoft.com/en-us/download/details.aspx?id=52763) and run TED into a new directory to avoid the evaluator's cache. The flags also work independently.

```bash
fresh=$(mktemp -d)
python -c 'import sys
from scripts.annotation_performance_evaluation import run_ted_evaluation
run_ted_evaluation("data/output/annotation_performance_experiment/method_outputs",
                   sys.argv[1], num_workers=5, mode="gpt_top1")' "$fresh"
python corrections/verify_results.py --webqsp-ms /path/to/WebQSP.test.json --ted-dir "$fresh"
```

The Microsoft file used here has SHA-256 `856f50eb1ede43b799b10ddd0a980e72c88475b1a2259491af57e5db410ded52`. The optional checks compare both WebQSP aggregates against the archived scores and the fresh Table 4 TED outputs against the June records.
