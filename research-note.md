# What the evaluation measures

[Project overview](README.md) · [Run-level results](data/search-results.csv) · [Discovery curves](data/discovery-curves.csv) · [Overlap counts](data/overlap.csv)

The December 9, 2026 study asked how many distinct API version hallucinations a search strategy could expose within a fixed budget. Its targeted prompts do not estimate how often developers encounter these errors in ordinary use.

## Main comparison

Each row shows the number of distinct findings after 800 test-pair selections. Values within a cell follow seed order 1, 2, 3. These labels refer to selection seeds 2026120601, 2026120602 and 2026120603. They do not control a provider's decoding randomness.

| Model | Feedback-guided | Random | Static ranking |
| --- | ---: | ---: | ---: |
| GPT-6.2 Astra | 180 / 144 / 176 | 86 / 71 / 62 | 61 / 56 / 53 |
| Claude Fable 5.2 | 152 / 154 / 172 | 67 / 65 / 59 | 47 / 54 / 60 |
| Gemini 4 Argon | 139 / 132 / 120 | 53 / 67 / 76 | 48 / 41 / 48 |
| **Mean per run** | **152.1** | **67.3** | **52.0** |

The nine matched comparisons each hold the model and selection seed fixed. Dividing the unrounded means gives **1,369 / 606 = 2.26×** versus random and **1,369 / 468 = 2.93×** versus static ranking. Feedback led in all nine comparisons. These are descriptive results for the tested configurations.

## How a run works

**Selection.** The search starts with 4,704 candidate API and release-pair combinations. Each of 16 batches selects 50 distinct combinations before seeing any answers from that batch. A selection uses one task format. A later batch can revisit a change with an unused format until it is retired or the formats are exhausted.

| Strategy | How it spends the next 50 selections |
| --- | --- |
| Random testing | Sample eligible changes uniformly, then pick an unused format for each. |
| Static ranking | Keep the initial ranking based on change frequency, magnitude and release recency. Break ties using the selection seed. |
| Feedback-guided fuzzing | Update scores from previous tests of the same change, similar change mechanisms, related APIs in the module and other releases of the same API. Weight the predicted chance of a finding by the estimated chance of reaching a decision. |

The static and feedback methods selected the same first batch in each comparison. Each strategy subsequently used only outcomes from its own selections. Identical selections within a model and seed could share a model response and review. The strategies could also reuse task text. Their results are therefore paired.

**Task construction.** Each pair asks for the same programming goal under two target releases. The generator receives release evidence. The model under test sees the task and code context. The framework reuses screened tasks and generates missing ones as needed.

The November 19 task-bank snapshot contained 2,577 direct calls, 1,942 tasks with input context and 1,222 integration tasks, each counted as a pair. Its 5,741 eligible pairs covered 2,970 API changes in 284 packages. Screening checked pair structure, API identity, reference signatures and visible leakage. The snapshot describes the reusable resource. December runs could use later additions, and screening alone cannot guarantee functional correctness.

**Verification.** The checker resolves the call the model actually made, which may differ from the intended API. A positive requires evidence that the requested release rejects the call and a different published release accepts it unchanged. The search for a compatible release can go beyond the two versions in the task. DeepSeek V4 Pro reviewed candidate findings against release evidence. Functional errors after a successful call are tracked separately.

**Budget and counting.** One selection consumes one unit even if task construction fails, an answer is truncated or the evidence is inconclusive. A pair can yield two answers. Findings are deduplicated within a run by Python package, resolved API and the pair of releases establishing the mismatch. Reversing the same pair does not add a finding. Unresolved selections remain in the budget and are reported separately in the CSV. Matched budgets do not imply equal numbers of requests, tokens or fees.

## Cross-run coverage

How many different failures did each strategy expose **at least once** across all nine runs?

| Strategy | Distinct findings | Distinct APIs | Python packages |
| --- | ---: | ---: | ---: |
| Feedback-guided | 498 | 386 | 101 |
| Random | 485 | 444 | 124 |
| Static ranking | 135 | 106 | 59 |

Feedback often rediscovered the same changes across models and seeds. For example, 201 of its 498 findings appeared in exactly one run, compared with 390 of 485 for random testing. Random testing reached more distinct APIs and packages when pooling runs. The **2.26×** comparison applies to average yield within a single run.

## How reliable are the findings?

The headline counts retain the original automated decisions. In a separate audit, Codex checked sampled positive answers against released source and replayed selected calls in isolated environments. This was an AI-assisted audit. No independent human review is claimed.

| Audit stage | Answers checked | Supported | False positives | Unresolved |
| --- | ---: | ---: | ---: | ---: |
| Initial sample, stratified across models and strategies | 48 | 46 | 2 | 0 |
| Additional sample from seeds 2 and 3 | 18 | 16 | 0 | 2 |
| Random draw from the remaining positive answers | 48 | 47 | 1 | 0 |
| **Combined, after follow-up checks** | **114** | **109** | **3** | **2** |

The audit counted shared answers once. It sampled positives across the broader study, including the ablations. Two of the 109 supported cases needed a different compatible release after the original evidence failed. In one false positive, a boolean bound to a parameter that expected a Black `Mode` object. The function body rejected it. Signature binding alone missed that error.

The sample describes positive answers across strategies. It does not establish recall or a population-wide precision estimate. As a sensitivity check, we removed ten answers with incorrect original evidence, unresolved judgments or results sensitive to the environment or definition. We recounted each run on its recorded sequence of tests. Feedback still led in **9/9** comparisons. A fresh search using corrected feedback could select different tests.

**Run conditions.** Prompts came primarily from Claude Opus 5.5, with a temporary Opus 5 substitution late in Astra seed 1. Some resumed runs retained 4,096-token rounds before the switch to 8,192. All three seed-3 runs used 8,192 throughout. Astra and Argon seed 3 also incorporated truncation into the estimate of whether a test could be resolved. Within each matched comparison the strategies shared the same round-level answer limits.

## Check the public numbers

Run `python3 scripts/summarize.py` from the repository root. It uses only the standard library. The [summary script](scripts/summarize.py) checks the three tables against one another.

- [Search results](data/search-results.csv) contains one row per model, seed and strategy. `findings_after_exclusions` reports the fixed-sequence sensitivity check.
- [Discovery curves](data/discovery-curves.csv) records cumulative distinct findings every 50 selections. The [figure script](scripts/plot_results.py) averages the three seeds at each budget.
- [Overlap](data/overlap.csv) counts items seen in exactly `runs_per_item` runs for each strategy. Summing a column yields the pooled count. Weighting each row by its run count recovers the corresponding sum of run-level counts.

The tables support arithmetic checks. Repeating the adaptive searches or reclassifying the underlying answers would require the private implementation, task bank and raw evidence. The [November pilot](https://github.com/ManfredShao/llm-api-version-hallucination-artifact/blob/f33955af45090c640880ad7428bf4a4f8c9e99d7/research-note.md) used different strategies and is excluded from these results.

## Earlier client-code example

I joined the project to audit earlier experiments and reproduce parts of [VerComFix](https://doi.org/10.1145/3830085). Of 722 high-confidence call sites from real projects, the checker could assess 636 and encountered errors on 86. Only six of the 636 calls distinguished the two releases compared. That observation motivated the paired task design.

A separate [NiceGUI call site][nicegui] shows why a version pin can matter.

```python
Multiprocess(config, target=Server.instance.run, sockets=[sock]).run()
```

The Uvicorn constructor [requires `target` in 0.40.0][old] and [rejects it in 0.51.0][new]. In the earlier experiment, Qwen3.5-27B and DeepSeek-Coder-6.7B both kept `target` for the newer release. The [example script](examples/check_uvicorn_binding.py) checks both signatures without starting a server. The [Redis example](README.md#replay-a-failure) executes a call from the December comparison.

```sh
uv run --isolated --with 'uvicorn==0.40.0' python examples/check_uvicorn_binding.py
uv run --isolated --with 'uvicorn==0.51.0' python examples/check_uvicorn_binding.py
```

[nicegui]: https://github.com/zauberzeug/nicegui/blob/4c5375de1d83ba274e5d769ce7caf57293767fcd/nicegui/ui_run.py#L309
[old]: https://github.com/Kludex/uvicorn/blob/0.40.0/uvicorn/supervisors/multiprocess.py
[new]: https://github.com/Kludex/uvicorn/blob/0.51.0/uvicorn/supervisors/multiprocess.py
