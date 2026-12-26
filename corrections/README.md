# Corrections to the ESWC 2026 paper

[Paper](https://doi.org/10.1007/978-3-032-25156-5_3) · [Results from the release](RESULTS.md) · [Guide to the historical sources](PROVENANCE.md) · [Results by table and method](conference_crosswalk.tsv) · [Code reviewed](https://github.com/nju-websoft/SQA/tree/7f5cbc96300ce69c9ae364cb30cd1b746f2d602a)

This note explains which version of TSS we used in the Wikidata study, how to trace the published results to the earlier drafts, and what changes when we evaluate the saved predictions with the released code.

## Table 1 and Table 2 · Manual annotation

**TSS in the Wikidata study.** We collected the manual annotations in December 2024. Section 5.1 used an early variant of TSS called **Test Suite F1** in the [December draft](../history/papers/ARR_2024_12_public.pdf). The four A.TSS values in Table 1 are the percentages from that draft expressed as decimals. Table 2 and Figures 3–4 use the same variant.

Like the released [Method 3 (`tss3`)](../scripts/manual_annotation_evaluation.py#L76-L170), this variant samples test cases from the gold query and averages answer-set F1. [Method 1](../src/metrics/minimum_TSS.py#L352-L372) implements Equation (3) by perturbing items shared by both queries and averaging Jaccard similarities. A single Wikidata query can yield a large number of possible replacements. At this scale, reusing a sampled test suite across suggestions for the same gold query is more practical than enumerating replacements for each query pair.

Readers can [verify the historical scores](../history/README.md#check-the-archive-offline), [run the current implementations](../README.md#examples), or follow Section 3.2 of the December draft to reimplement the early procedure.

### Historical scores and timing

**Which suggestions did annotators receive?** For both QuAD settings, the quality scores reported in Table 1 were computed on an earlier batch of predictions than those provided to annotators. In the later batch, the recorded scoring and annotation queries differed for [19 of 200 questions](table1_choices.tsv) under the default QuAD setting. Excluding these questions from both methods leaves QuAD ahead of QueryAgent in both Suite F1 (0.312 vs. 0.169) and TED (0.592 vs. 0.724).

Each pair below gives Suite F1 / TED over all 200 questions. We distinguish the [scores saved with the assignments](../history/data/manual/) from [TED recomputed on the assigned queries](PROVENANCE.md#offline-checks). The last column uses valid times only.

| Setting | Table 1 scores | Scores saved with assignments | TED on assigned queries | Mean seconds, printed → checked |
|---|---:|---:|---:|---:|
| No suggestion | — | — | — | 112.1 → 112.1 |
| QueryAgent | 0.168 / 0.720 | 0.168 / 0.720 | 0.741 | 92.1 → 92.1 |
| QueryAgent+g | 0.366 / 0.533 | 0.366 / 0.533 | 0.566 | 75.8 → 75.8 |
| QuAD | 0.336 / 0.602 | 0.345 / 0.589 | 0.627 | 71.2 → **72.0** |
| QuAD+g | 0.535 / 0.451 | 0.513 / 0.460 | 0.491 | 52.2 → 52.2 |

We received 999 of 1,000 assignments and recovered 980 valid times. For QuAD, [14,322 seconds divided by 199 valid times](../history/data/manual/times.tsv) gives 72.0 seconds per question. Both QuAD settings still had shorter mean times than their QueryAgent counterparts.

### QueryAgent on Wikidata

We adapted QueryAgent to Wikidata for this study. Of its 400 suggestions, 176 began with `SELECT *`. The [June evaluation](RESULTS.md#table-1--manual-annotation) assigned all 176 a Method 3 score of 0 and TED of 1. The [action records](queryagent_select_star.tsv) show that 158 reached the seven-action limit without an explicit `execute()`. The other 18 ended with `execute()` (6 default, 12 +g). A wildcard alone does not establish that execution failed.

We paired the methods by question ID within each setting. Each row starts with all 200 pairs and applies one exclusion based on QueryAgent. Values are **QuAD / QueryAgent**. The gap is QuAD minus QueryAgent for Method 3, calculated before rounding. TED uses the June LC2 scores.

| Setting | Pairs excluded | Pairs kept | Method 3 ↑ | Gap | TED ↓ |
| --- | ---: | ---: | ---: | ---: | ---: |
| Default | None | 200 | 0.290 / 0.172 | +0.117 | 0.593 / 0.718 |
| Default | Star with `execute()` | 194 | 0.288 / 0.178 | +0.110 | 0.592 / 0.710 |
| Default | All `SELECT *` | 91 | 0.406 / 0.379 | +0.027 | 0.482 / 0.381 |
| Default | TSS exceptions | 91 | 0.395 / 0.379 | +0.016 | 0.493 / 0.381 |
| +g | None | 200 | 0.510 / 0.367 | +0.143 | 0.449 / 0.533 |
| +g | Star with `execute()` | 188 | 0.516 / 0.390 | +0.126 | 0.437 / 0.503 |
| +g | All `SELECT *` | 133 | 0.555 / 0.552 | +0.003 | 0.388 / 0.297 |
| +g | TSS exceptions | 133 | 0.555 / 0.552 | +0.003 | 0.392 / 0.297 |

Excluding only the 18 explicit executions changes the two gaps by less than 0.02. Excluding all wildcard queries reduces them to 0.027 and 0.003, and QueryAgent then has lower TED in both settings. These subsets change the mix of questions. The full-sample scores reflect both suggestion coverage and the scorer’s handling of queries. The time comparisons above use the original valid timings throughout.

The June log records 176 Method 3 scoring exceptions. They overlap with 174 of the 176 wildcard queries. Both filters keep the same number of pairs but select different questions. [Data and verification steps](PROVENANCE.md#queryagent-action-records)

### Annotation time and error analysis

**Figure 3 and Table 2.** The [released script](../scripts/manual_annotation_evaluation.py#L578-L595) plots 880 annotations in Figure 3. Table 2 excludes 21 for which the script could not count hops. The paper describes counting hops in the gold query. The [script](../scripts/manual_annotation_evaluation.py#L312-L325) counts them in the human annotation, falling back to the suggested query. Switching to the gold query moves 289 of the same 859 annotations to a different hop group.

**The gap in mean annotation time between the lowest and highest quality bins was larger for multi-hop questions under both grouping rules.** When we counted hops in the gold query, multi-hop questions averaged 132.1 seconds at TSS = 0 and 22.5 seconds at TSS > 0.75. The corresponding single-hop means were 66.4 and 16.8 seconds.

Each cell gives the mean time in seconds and the number of annotations in parentheses. We used the scores saved with the assignments. Multi-hop combines all questions with more than one hop.

| Hop source | Question | TSS = 0 | (0, 0.25] | (0.25, 0.75] | (0.75, 1] |
|---|---|---:|---:|---:|---:|
| Script | Single-hop | 65.3 (268) | 45.2 (20) | 27.9 (8) | 15.8 (119) |
| Script | Multi-hop | 140.6 (238) | 92.8 (52) | 82.6 (30) | 20.5 (124) |
| Gold | Single-hop | 66.4 (242) | 30.9 (26) | 9.2 (5) | 16.8 (181) |
| Gold | Multi-hop | 132.1 (264) | 107.1 (46) | 80.5 (33) | 22.5 (62) |

| Hop source | Question | TED = 1 | [0.75, 1) | [0.25, 0.75) | [0, 0.25) |
|---|---|---:|---:|---:|---:|
| Script | Single-hop | 67.1 (232) | 31.9 (7) | 51.5 (51) | 16.7 (125) |
| Script | Multi-hop | 139.4 (214) | 97.4 (8) | 91.7 (111) | 22.6 (111) |
| Gold | Single-hop | 65.4 (195) | 54.5 (4) | 51.9 (62) | 19.5 (193) |
| Gold | Multi-hop | 130.1 (251) | 71.3 (11) | 95.8 (100) | 19.1 (43) |

The lowest quality bins include 169 control assignments and 96 empty predictions. The same pattern holds for both metrics when we restrict the comparison to the 594 nonempty suggestions. [Full breakdown by hop count](table2_by_hop.tsv) · [Comparison with the printed means](conference_crosswalk.tsv)

**Figure 4.** We used predictions from an earlier batch and recorded their scores and correctness labels separately. Of the 321 outputs with answer F1 = 1, we excluded eight with wildcard projections (`SELECT *`), leaving 313 records representing 311 distinct query pairs. The text reported 234 positives from an earlier set of labels. The curves match the [later labels](../history/data/manual/labels.tsv), with 229 positives. Three of these had no entity overlap. The count of 11 in the text included partial overlaps.

**TSS showed a more balanced trade-off between false negatives and false positives in this sample.** At 16 of the [20 thresholds tested](../history/data/manual/thresholds.tsv) (0.81 through 0.96), TSS missed fewer correct queries than TED and accepted fewer incorrect queries than answer F1. At 0.90, the false negative / false positive counts were 16 / 13 for TSS, 22 / 0 for TED and 0 / 84 for answer F1. This observation applies to the earlier Suite F1 variant on this selected sample. It does not establish the same trade-off for Equation (3).

## Table 3 · Downstream question answering

The main question was whether queries constructed by QuAD provide effective training supervision for downstream question answering. The results still support that conclusion. We revise the reported margins because the comparisons depend on the evaluation split and how F1 is aggregated.

| Dataset | Published F1 (%) for QuAD / QuAD+g | Offline check (%) | Evaluation conditions |
|---|---:|---:|---|
| CWQ | 49.6 / 61.4 | **49.3** / 61.4 | Archived scores over all 3,531 questions, with failures scored zero |
| GrailQA | 70.9 / 72.6 | 70.9 / 72.6 | All 6,763 development questions. Early stopping differed between runs. |
| WebQSP | 74.1 / 75.5 | 74.1 / 75.5 | Microsoft references, harmonic mean of mean precision and mean recall |

### CWQ · Test set

The saved summary for GMT-KBQA trained on QuAD queries gives 49.581% F1. Averaging the [saved scores](../history/data/kbqa/shared/cwq/GMT-KBQA/QuAD.jsonl.gz) over [all 3,531 questions](PROVENANCE.md#offline-checks), with failures scored zero, gives 49.2501%. We have not established why the summary differs from the per-question mean.

At Table 3's precision, the correction lowers F1 by 0.3 percentage points, from 49.6% to **49.3%**. The lead over [QGG (40.4%)](https://aclanthology.org/2020.acl-main.91.pdf#page=5) narrows from 9.2 to **8.9 percentage points**, a reduction of about 3% in the margin. [Rescoring the same predictions with the released reference answers](RESULTS.md#table-3--downstream-question-answering) gives 49.1% and 61.3% for QuAD and QuAD+g, respectively.

### GrailQA · Development set

We originally reported a lead of 8.2 percentage points by comparing Pangu + QuAD's development F1 (70.9%) with [100-shot Pangu-Codex's hidden test F1 (62.7%)](https://aclanthology.org/2023.acl-long.270.pdf#page=7). To compare both methods on the development set, we [weighted the F1 scores](PROVENANCE.md#grailqa-in-table-3) in [Pangu's Table D.4(a)](https://aclanthology.org/2023.acl-long.270.pdf#page=17) by the number of questions in each group. **On the GrailQA development set, Pangu + QuAD scored approximately 5.6 percentage points higher than 100-shot Pangu-Codex (70.9% vs. an estimated 65.3%).**

| Method | Training or prompting setup | Dev F1 (%) |
|---|---|---:|
| [KB-BINDER (6)](https://arxiv.org/pdf/2309.04695#page=6) | GPT-3.5-turbo, 40-shot, reproduced by KB-Coder | 50.8 ± 2.8 |
| [QueryAgent](https://aclanthology.org/2024.acl-long.274.pdf#page=6) | GPT-3.5-turbo, one-shot | 60.5 |
| [Pangu](https://aclanthology.org/2023.acl-long.270.pdf#page=7) | T5-base, gold training queries | 82.8 |
| [Pangu + QuAD](../history/data/kbqa/shared/grailqa/Pangu/QuAD.jsonl.gz) | T5-base, constructed training queries | **70.9** |
| [Pangu + QuAD+g](../history/data/kbqa/shared/grailqa/Pangu/QuAD_gold.jsonl.gz) | T5-base, constructed training queries with gold entities | **72.6** |

**Early stopping.** We selected checkpoints by logical form exact match on the development set, stopping after three epochs without improvement. QuAD used gold logical forms for all 6,763 questions. QuAD+g used generated logical forms for 5,685 of those questions. Both runs therefore used development questions for model selection and evaluation.

Both QuAD runs score above the two prompting baselines shown here and below Pangu trained on gold queries. The different early stopping conditions prevent us from isolating the effect of gold entities.

**Historical comparison.** The [June 2024 draft](../history/papers/ARR_2024_06_public.pdf#page=7) reported 63.1% for an earlier Pangu + QuAD run on the hidden test set, where [QGG scored 36.7%](https://aclanthology.org/2021.acl-demo.39.pdf#page=6). We rescored that earlier run on dev and obtained 62.7%. The [source notes](PROVENANCE.md#grailqa-in-table-3) list the test results and a separate estimate of Pangu-Codex's dev F1.

### WebQSP · Aggregating F1

We used Microsoft’s `WebQSP.test.json` for the comparison below. The bundled `webqsp_test.json` gives different scores with the same predictions. [Both reference sets and aggregation rules](RESULTS.md#table-3--downstream-question-answering)

For each question, the [released evaluator](../scripts/kbqa_performance_evaluation.py#L292-L316) selects the reference parse with the highest F1. Table 3 reports the harmonic mean of mean precision and mean recall. Averaging F1 over the same 1,639 questions gives **71.7% for [QuAD](../history/data/kbqa/shared/webqsp/Pangu/QuAD.jsonl.gz) and 72.7% for [QuAD+g](../history/data/kbqa/shared/webqsp/Pangu/QuAD_gold.jsonl.gz)**.

The released [QGG](https://github.com/lanyunshi/Multi-hopComplexKBQA/blob/master/code/Evaluation.py#L13-L39) and [RoG](https://github.com/RManLuo/reasoning-on-graphs/blob/ccf8ec847bf61005a1b27cc9e5aff5c8ead7a24b/src/qa_prediction/evaluate_results.py#L86-L109) scorers average per-question F1. On that basis, QuAD+g falls below [QGG's reported 74.0%](https://aclanthology.org/2020.acl-main.91.pdf#page=5) and remains above [RoG's 70.8%](https://arxiv.org/pdf/2310.01061#page=7). We withdraw the claimed leads of 1.5 and 4.7 percentage points. Answer matching also differs across scorers, so these figures are for reference.

## Table 4 · Automatic annotation

**Evaluation splits.** Section 5.3 refers to the three evaluation samples collectively as “test sets.” We sampled 1,000 questions per dataset from the official test splits of CWQ and WebQSP and the development split of GrailQA, whose test queries and answers are hidden. Footnote 5 in both the [June 2024 draft](../history/papers/ARR_2024_06_public.pdf#page=7) and the [December 2024 draft](../history/papers/ARR_2024_12_public.pdf#page=8) made this distinction explicit. It was omitted in later versions. Clarifying the [sample sources](PROVENANCE.md#evaluation-splits-in-table-4) leaves the scores and rankings unchanged.

**TSS and the row limit.** The [June 2026 evaluation](../README.md#technical-features--correction) used Virtuoso's `MaxReturnRows=200000`. The released [Method 1 code](../src/metrics/minimum_TSS.py#L188-L194) applies the same [200,000-row limit](../src/core/common.py#L248) to perturbation queries that lack a `LIMIT` clause. This setting matters for reproducibility. When results are truncated, changing the limit can change both the perturbations and the answer sets used to [compute TSS](../src/metrics/minimum_TSS.py#L431-L452). We did not save the exact Virtuoso settings for the original Table 4 runs.

**Implementation details.** The [released Method 1 implementation](../src/metrics/minimum_TSS.py#L118-L151) retains the original values of isolated numerical literals in filters. Section 3.2 describes sampling three values instead. We also correct Section 5.1. Two queries with different entity sets can still score 1 if their answers agree on every [evaluated perturbation](../src/metrics/minimum_TSS.py#L414-L452).

**Historical scores.** We missed four discrepancies between the published baseline scores and the historical per-question means.

| Dataset and method | ESWC | Saved header | Historical mean | Later archive |
|---|---:|---:|---:|---:|
| CWQ QGG-A | 0.076 | 0.076026 | 0.038026 | 0.039 |
| CWQ QueryAgent | 0.106 | 0.106517 | 0.053517 | 0.060 |
| CWQ LSQ-A | 0.036 | 0.003698 | 0.003698 | 0.004 |
| WebQSP QGG-A | 0.665 | 0.665395 | 0.665795 | 0.686 |

For CWQ, the QGG-A and QueryAgent files each contain 1,000 questions. Their header averages imply totals 38 and 53 points above the sums of the saved scores, respectively. The cause of these discrepancies within the files remains unknown.

**Correcting these four values leaves all Table 4 TSS rankings unchanged.** All three affected CWQ baselines were reported too high. QuAD still scores 0.236 against 0.132 for QGG+, the strongest CWQ baseline. On WebQSP, correcting QGG-A to 0.666 leaves it ahead of QuAD (0.554) and behind QuAD+g (0.669). QuAD+g ranks first on all three datasets, and default QuAD leads the baselines on CWQ and GrailQA.

The separate [June evaluation](../README.md#technical-features--correction) shows one change in TSS ranking. On WebQSP, QuAD (0.630) moves ahead of QGG+ (0.618) while remaining behind QGG-A (0.686).

**TED is sensitive to query normalization.** On CWQ, QuAD scores better in the June 2026 evaluation than in Table 4 (0.451 vs. 0.543, lower is better). It also moves ahead of QueryAgent, whose TED rose from 0.528 to 0.644. Across both QuAD settings and all three datasets, four of the six scores improved.

With the June predictions and references [held fixed](ted_filter.tsv), removing a matching `FILTER NOT EXISTS` [name check](../src/metrics/minimum_TED.py#L42-L62) lowered mean TED for both QuAD settings on all three datasets. On CWQ, TED fell from 0.552 to 0.451 for QuAD and from 0.484 to 0.355 for QuAD+g. QueryAgent scored 0.644 in both runs. QuAD therefore led QueryAgent even with the check retained. Differences in the prediction batches limit direct comparisons with the paper.

Aggregating saved scores reproduces all 18 TSS and 18 TED entries in the repository tables. A separate [offline TED run](PROVENANCE.md#offline-checks) matches 15 of 18 to three decimals. The [three differences](RESULTS.md#fresh-ted-check) involve nine LSQ-A predictions across 17,999 scored records.
