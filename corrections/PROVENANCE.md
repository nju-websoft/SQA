# Finding the records behind each ESWC result

[Corrections](README.md) · [ESWC comparison file](conference_crosswalk.tsv) · [Draft table index](../history/tables.tsv) · [Draft figures](../history/figures.tsv)

| ESWC location | Where to look | What the link establishes |
|---|---|---|
| Table 1 | [December 2024](../history/papers/ARR_2024_12_public.pdf), Table 1 and [February 2025](../history/papers/ARR_2025_02_public.pdf), Table 1 | The February table matches all 13 printed values. December identifies the four Suite F1 scores. Both tables use the same archived score fields for this comparison. |
| Table 2 and Figure 3 | [Manual evaluation](../scripts/manual_annotation_evaluation.py#L578-L595) and the released assignments | No draft has a corresponding Table 2. The historical archive gives only group totals for timing. Scatter plots in earlier drafts cannot establish the exact ESWC sample. |
| Figure 4 | February Figure 4 and [threshold counts](../history/data/manual/thresholds.tsv) | Two versions of the labels survive. The curves use the later version. |
| Table 3 | February Table 3 and [KBQA records](../history/data/kbqa/shared/) | All six QuAD results agree in print. We have no run for the 69.5% reported in December Table 2 and February appendix Table 4. |
| Table 4, TSS | February Table 2 | All 18 values agree in print. Four differ from the historical means. |
| Table 4, TED | [June 2024](../history/papers/ARR_2024_06_public.pdf), Table 3 | Comparison only. 17 of 18 values agree. WebQSP QGG-A is 0.186 in June and 0.185 in ESWC. The precise ESWC inputs remain unconfirmed. |

In June Table 3, `QuAD w/ linking` corresponds to the later default setting and `QuAD` to QuAD+g. The June index uses `QGG` for QGG+. Some comparison files were saved after the draft dates. Matching numbers alone cannot identify the original run.

## Reading the comparison file

Select `conference_table`, `group`, `measure` and, for Table 2, `interval`. Of 87 entries, 55 link to draft rows. The other 32 are the Table 2 means. Table 3 covers our six results only.

- `printed` is the ESWC value. `relation` distinguishes matching printed values, earlier metrics, comparisons and results without a draft table.
- `history_file` is relative to this directory. `history_summary`, `history_reaggregated` and `history_check` refer to the draft record. A match there applies to the draft.
- `release_archive` uses the issued assignments for Tables 1–2 and the later evaluation for Table 4. `n` counts records in the archived Table 2 bin.
- `offline_check` is a separate calculation. Blanks indicate unavailable or inapplicable checks.

## Checking the Table 1 assignments

For QuAD, the [historical records](../history/data/manual/) store the first candidate from the earlier batch in `ledger_query` and the reranked choice in `top1_query` when available. The later assignments use `issued_query` where it differs from `ledger_query`. The [19 disagreements](table1_choices.tsv) compare two selections within this later batch. Both rank columns give positions in the same candidate list, starting at 1. The `case` numbers match the historical records.

Using the [LC2 entry point](../scripts/recompute_annotation_metrics.py#L175-L214) with the same reference for each pair, the scoring file’s selection reproduces the attached TED for all 19 questions. The assigned query gives a different TED for 13 and the same TED for six. We could not check the original Suite F1 executions individually. Excluding these 19 questions from both default settings, the remaining 181 questions average 0.312 / 0.592 for QuAD and 0.169 / 0.724 for QueryAgent (saved Suite F1 / TED).

## Reconstructing Table 2

The [hop comparison](table2_by_hop.tsv) uses `annotation_result_with_metric_original.json` in the [released data](#offline-checks). Apply [the script's filters](../scripts/manual_annotation_evaluation.py#L292-L325) and keep the 859 rows with `get_annotation_hop(item) > 0`. Use that count for `script` and `get_number_of_hop(item["golden_sparql_query"])` for `gold`. Both use the same [score bins](../scripts/manual_annotation_evaluation.py#L355-L359) and saved `test_suite`, `TED` and `time` fields.

For each bin, `n` counts annotations and `mean_s` gives mean seconds. The `>1` rows pool the 2, 3 and >3 groups before rounding. Columns marked `shown` include only nonempty suggestions. With the script's grouping, 28 of the 32 original means match the paper and four differ by 0.1 seconds.

## GrailQA in Table 3

**Development set.** The [released evaluator](../scripts/kbqa_performance_evaluation.py#L649-L705) gives full credit for a logical form match and otherwise computes answer-set F1. On the same 6,763 question IDs, Pangu + QuAD scored 62.6967% in the [June 2024 run](grailqa_june_dev.tsv) and 70.9435% in the [ESWC run](../history/data/kbqa/shared/grailqa/Pangu/QuAD.jsonl.gz). [QuAD+g](../history/data/kbqa/shared/grailqa/Pangu/QuAD_gold.jsonl.gz) scored 72.5799%. Average the per-question `f1` values and multiply by 100. The June dev score was reconstructed for this check.

Training logs show that all three runs used [Pangu's early stopping rule](https://github.com/dki-lab/Pangu/blob/main/acl_configs/grail_train_t5.jsonnet#L21-L47). Validation used generated logical forms for 5,534 questions in June, gold logical forms for 6,763 in ESWC QuAD, and generated logical forms for 5,685 in ESWC QuAD+g. The KB-BINDER dev result is the mean and standard deviation of three GPT-3.5-turbo runs in [KB-Coder, Table 2](https://arxiv.org/pdf/2309.04695#page=6).

**Hidden test set (13,231 questions).** These results are provided separately for historical comparison. Neither ESWC QuAD score in Table 3 comes from this split.

| Method | Test F1 (%) | Source |
|---|---:|---|
| QGG | 36.7 | [GrailQA, Table 3](https://arxiv.org/pdf/2011.07743#page=8) and [ReTraCk, Table 2](https://aclanthology.org/2021.acl-demo.39.pdf#page=6) |
| KB-BINDER (6), Codex, 40-shot | 56.0 | [KB-BINDER, Table 2](https://aclanthology.org/2023.acl-long.385.pdf#page=6) |
| Pangu-Codex, 100-shot | 62.7 | [Pangu, Table 1(a)](https://aclanthology.org/2023.acl-long.270.pdf#page=7) |
| Pangu T5-base, gold training queries | 79.9 | [Pangu, Table 1(a)](https://aclanthology.org/2023.acl-long.270.pdf#page=7) |
| Pangu + QuAD, June 2024 | 63.1 | [June draft, Table 2](../history/papers/ARR_2024_06_public.pdf#page=7) and [archived score](../history/tables.tsv#L16) |

The [June test predictions](../history/data/kbqa/jun24/grailqa/Pangu/QuAD.jsonl.gz) cover all 13,231 questions. The [test labels are hidden](https://dki-lab.github.io/GrailQA/), so we quote the archived score. The June dev score rounds to 62.7%, coincidentally the same as Pangu-Codex's test score.

**Pangu-Codex dev estimate.** Pangu reports no overall dev F1 for its 100-shot Codex run. Weighting the rounded scores in [Table D.4(a)](https://aclanthology.org/2023.acl-long.270.pdf#page=17) by the [question counts](grailqa_june_dev.tsv) for one through four relations gives (4,950 × 73.9 + 1,528 × 43.4 + 283 × 33.0 + 2 × 16.7) / 6,763 ≈ **65.3%**. We use the one-decimal scores shown in the correction to calculate the approximate gap (70.9 − 65.3 = 5.6 percentage points). The dev table lists only directly reported or recomputed scores.

## Evaluation splits in Table 4

The [released evaluator](../scripts/annotation_performance_evaluation.py#L33-L37) uses 1,000 questions each from CWQ test, GrailQA dev and WebQSP test. We matched the question IDs in the [June 2024 records](../history/data/automatic/jun24/) to these samples. The [February 2025 draft](../history/papers/ARR_2025_02_public.pdf#page=7) already referred to all three as test sets, but the [GrailQA records](../history/data/automatic/feb25/grailqa/) still use the same development sample.

QueryAgent lacks one GrailQA prediction (`4301141016000`) in both archives and the June 2026 release. The [June 2024 TED and Suite F1 averages](../history/tables.tsv#L51-L53) use 1,000 as the denominator. The [February 2025 TSS average](../history/tables.tsv#L151) uses the 999 recorded scores (0.527). Counting the missing prediction as zero would give 0.526, with no change in rank.

## QueryAgent action records

We matched the 400 saved QueryAgent queries to the issued suggestions by setting and question ID. All 400 SPARQL strings matched exactly. The [trace extract](queryagent_select_star.tsv) covers the 176 queries beginning with `SELECT *`. It lists the setting, question ID, number of logged actions and whether the last logged action was `execute()`. A seventh action can itself be an explicit execution. We use the last action to distinguish the two cases. The ZIP contains the queries and scores. The last-action flag comes from the historical run records and cannot be inferred from the query text.

The [paired check](verify_results.py) matches these IDs to `annotation_result_with_metric_reproduce.json` and reads the last Method 3 run in `evaluation.log`. There were 172 wildcard projection errors and four parse errors. Two parse errors involved wildcard queries. The remaining two wildcard queries shared a gold query whose test suite could not be generated. The [scorer](../scripts/manual_annotation_evaluation.py#L124-L166) assigns zero on a missing suite or an exception. QuAD supplied no suggestion on 70 default and 58 +g questions, also scored zero. The original Suite F1 scores and the June Method 3 scores are reported separately.

## Offline checks

We used [code version 7f5cbc9](https://github.com/nju-websoft/SQA/tree/7f5cbc96300ce69c9ae364cb30cd1b746f2d602a) and the [released data ZIP](https://drive.google.com/file/d/1xnF1W7q05sglsWl6ddvBbBJyJgso4Cyg/view?usp=drive_link) with SHA-256 `3f174542282a5556d95e459b5a561277682fe57517a309864b4c1a202864d04b`. We used saved predictions without retraining or querying either knowledge base.

For manual TED, the [main entry](../scripts/manual_annotation_evaluation.py#L173-L205) uses `REQUMA` for the reference. The [alternative entry](../scripts/recompute_annotation_metrics.py#L175-L214) uses `LC2`, which applies [`DISTINCT` normalization](../src/sparql/sparql_utils.py#L1565-L1569) to both queries. The offline column uses the main entry. Figure 4 reads a separate saved file even when other scores are recomputed.

For CWQ in Table 3, the [archive check](../history/verify.py#L78-L100) divides the sum of per-question F1 by all 3,531 test questions. The released [offline aggregation function](../scripts/kbqa_performance_evaluation.py#L1088-L1114) averages only the scores present in the prediction files. Its denominators are 3,198 for QuAD and 3,082 for QuAD+g, giving 54.38% and 70.36%, respectively. This difference in denominators does not explain the historical summary of 49.581%. The [second CWQ row](RESULTS.md#table-3--downstream-question-answering) uses the same denominator of 3,531 as the archive check. It matches predictions by question ID and recomputes F1 using `answer` and `gt_answer` from `*results.json_new_with_answers.json`.

For Table 4 we aggregated `tss_new` and `ted_new`, excluding the incomplete `tss_new_odbc` run. We also ran [TED](../scripts/annotation_performance_evaluation.py#L261) with `mode="gpt_top1"` in an empty output directory to avoid cached results. For LSQ-A on CWQ, GrailQA and WebQSP we obtained 0.730, 0.436 and 0.421, respectively. The archive gives 0.732, 0.438 and 0.422.

For the [TED comparison](ted_filter.tsv), we scored the same June predictions against the same references twice with `mode="gpt_top1"` and fresh output directories. The first run skipped only the [substitution that removes the name check](../src/metrics/minimum_TED.py#L55). The second used the released scorer unchanged. The last three columns count predictions with lower, higher or unchanged TED in the second run (tolerance `1e-8`). For QueryAgent on GrailQA, the scorer divides the sum of 999 recorded scores by 1,000 in both runs.
