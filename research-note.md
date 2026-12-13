# Evaluation protocol and results

[Project overview](README.md) · [Run-level data](data/search-results.csv) · [Discovery curves](data/discovery-curves.csv) · [Overlap counts](data/overlap.csv)

## Main comparison

How many distinct API version mismatches can each strategy uncover with **800 test pairs**? Each cell lists findings for three matched selection seeds in the December 2026 study.

| Model | Feedback-guided | Random | Static ranking |
| --- | ---: | ---: | ---: |
| GPT-6.2 Astra | 180 / 144 / 176 | 86 / 71 / 62 | 61 / 56 / 53 |
| Claude Fable 5.2 | 152 / 154 / 172 | 67 / 65 / 59 | 47 / 54 / 60 |
| Gemini 4 Argon | 139 / 132 / 120 | 53 / 67 / 76 | 48 / 41 / 48 |
| **Mean per run** | **152.1** | **67.3** | **52.0** |

Feedback and static ranking started with the same 50 test pairs in each comparison. By 400 pairs, feedback averaged **74.0** findings, random testing **34.8** and static ranking **33.4**. At 800 pairs, dividing the unrounded means gives **1,369 / 606 = 2.26×** versus random testing and **1,369 / 468 = 2.93×** versus static ranking.

## How a run works

Each strategy selects 50 distinct API changes per round for 16 rounds from a pool of 4,704 changes. A later round can revisit a change with an unused task format. The three selection seeds are 2026120601, 2026120602 and 2026120603.

| Strategy | Selection rule |
| --- | --- |
| Random testing | Sample eligible changes uniformly, then choose an unused format for each. |
| Static ranking | Rank changes by frequency, magnitude and release recency. Use the seed to break ties. |
| Feedback-guided fuzzing | Combine evidence from the current change, similar changes, related APIs in the module and other releases of the same API. Multiply the estimated probability of a finding by the probability of reaching a decision. |

The fuzzer updates its ranking using only its own selections. Within a model and seed, strategies can share an answer and review when they select the same test. Each selection counts against the budget, including unresolved cases.

**Task construction.** The generator sees release evidence. The model under test receives the programming goal, target version and code context. The November 19 task bank held 5,741 screened pairs across 2,970 API changes in 284 packages. These comprised 2,577 direct calls, 1,942 tasks with input context and 1,222 integration tasks. The framework reuses screened tasks and generates new pairs as needed.

**Verification.** The checker resolves the actual call from imports and code context. A version hallucination requires evidence that the target release rejects the call and another published release accepts it unchanged. The checker can search beyond the two releases in the task. DeepSeek V4 Pro reviewed candidate findings against release evidence. Insufficient evidence leaves a case unresolved.

## Cross-run coverage

A finding counts once per package, resolved API and pair of releases, regardless of direction. Pooling the nine runs of each strategy removes repeat discoveries across models and seeds.

| Strategy | Distinct findings | Distinct APIs | Python packages |
| --- | ---: | ---: | ---: |
| Feedback-guided | 498 | 386 | 101 |
| Random | 485 | 444 | 124 |
| Static ranking | 135 | 106 | 59 |

The [overlap data](data/overlap.csv) show why the gap narrows across runs. Feedback rediscovered 297 of its 498 findings in multiple runs, compared with 95 of 485 for random testing.

## Source and runtime checks

In a separate audit across strategies and ablations, Codex checked 114 sampled positive answers against released source and replayed selected calls. **109 had supporting evidence**, including two that required a different comparison release. Three were false positives and two remained unresolved.

A conservative recount excluded ten answers with disputed evidence or results sensitive to the setup. Feedback still led in **all nine comparisons** on the recorded test sequences. The [run-level table](data/search-results.csv) includes both counts.

<details>
<summary>Run settings and sampling details</summary>

Claude Opus 5.5 generated most new tasks. Opus 5 generated some late in Astra seed 1. The three strategies shared the same answer limit within each matched round. Some runs retained 4,096-token rounds before moving to 8,192. All seed-3 runs used 8,192 throughout. Astra and Argon seed 3 also counted truncations when estimating how often a test yields a decision.

The audit included an initial stratified sample of 48 answers (46 supported), 18 further answers from seeds 2 and 3 (16 supported after follow-up), and a random sample of 48 from the remaining positives (47 supported). Shared responses counted once. The original automated decisions determine the main results.

</details>

## Recompute the results

From the repository root, use Python 3.10+ and [uv](https://docs.astral.sh/uv/).

```sh
python3 scripts/summarize.py
uv run scripts/plot_results.py
```

The [summary script](scripts/summarize.py) checks the three public tables and computes per-run averages, paired wins and pooled counts. The [plot script](scripts/plot_results.py) draws the mean across three seeds at each 50-pair checkpoint.

## Earlier client-code example

While auditing earlier experiments and reproducing parts of [VerComFix](https://doi.org/10.1145/3830085), I examined how often real calls exercised an API change. Of 722 call sites, the checker could assess 636. Six distinguished the two releases under test.

A separate [NiceGUI call site][nicegui] illustrates such a change.

```python
Multiprocess(config, target=Server.instance.run, sockets=[sock]).run()
```

Uvicorn [requires `target` in 0.40.0][old] and [rejects it in 0.51.0][new]. In an earlier experiment, Qwen3.5-27B and DeepSeek-Coder-6.7B both kept `target` for the newer release. The [binding check](examples/check_uvicorn_binding.py) tests both signatures locally.

```sh
uv run --isolated --with 'uvicorn==0.40.0' python examples/check_uvicorn_binding.py
uv run --isolated --with 'uvicorn==0.51.0' python examples/check_uvicorn_binding.py
```

[nicegui]: https://github.com/zauberzeug/nicegui/blob/4c5375de1d83ba274e5d769ce7caf57293767fcd/nicegui/ui_run.py#L309
[old]: https://github.com/Kludex/uvicorn/blob/0.40.0/uvicorn/supervisors/multiprocess.py
[new]: https://github.com/Kludex/uvicorn/blob/0.51.0/uvicorn/supervisors/multiprocess.py
