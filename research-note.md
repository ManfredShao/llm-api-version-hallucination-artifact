# Evaluation protocol and results

[Project overview](README.md) · [Main comparison](#main-comparison) · [Astra ablations](#astra-ablations) · [Recompute the results](#recompute-the-results)

## Main comparison

The December 2026 main comparison tested three strategies on three commercial LLMs with three selection seeds per model and **800 test-pair selections per run**.

![Cumulative discovery curves for three models. Feedback-guided search starts with static ranking and finishes ahead of both baselines.](figures/comparison.png)

*Each curve averages cumulative findings over three seeds for that model.*

Feedback and static ranking started with the same 50 selections within each model and seed. By 400 pairs, feedback, random testing and static ranking averaged **74.0**, **34.8** and **33.4** findings. At 800 pairs, dividing the unrounded means gives **2.26×** versus random testing (1,369 / 606) and **2.93×** versus static ranking (1,369 / 468). [Run-level data](data/search-results.csv) · [Discovery curves](data/discovery-curves.csv)

<details>
<summary>Findings by model and seed</summary>

Each cell lists results for seeds 1, 2 and 3.

| Model | Feedback-guided | Random | Static ranking |
| --- | ---: | ---: | ---: |
| GPT-6.2 Astra | 180 / 144 / 176 | 86 / 71 / 62 | 61 / 56 / 53 |
| Claude Fable 5.2 | 152 / 154 / 172 | 67 / 65 / 59 | 47 / 54 / 60 |
| Gemini 4 Argon | 139 / 132 / 120 | 53 / 67 / 76 | 48 / 41 / 48 |
| **Mean per run** | **152.1** | **67.3** | **52.0** |

</details>

## How a run works

**Tasks and budget.** Each of 16 rounds selects 50 distinct changes from a pool of 4,704 API–release pairs. Each selection pairs one change with one task format. The two task prompts share a programming goal and specify different target releases. The generator uses signatures and source from both releases. A later round can revisit an eligible change with an unused format. The November 19 task bank contained 5,741 statically screened pairs. These included 2,577 direct-use, 1,942 input-context and 1,222 integration pairs. Every selection consumes one slot, including selections that end unresolved.

| Strategy | Selection rule |
| --- | --- |
| Random testing | Sample eligible changes uniformly, then choose an unused format. |
| Static ranking | Keep the initial score based on change frequency, magnitude and release recency. The seed breaks ties. |
| Feedback-guided fuzzing | Estimate the chance of a hit among resolved tests using evidence from the same change, similar changes, APIs in nearby modules and other releases of the same API. Multiply that estimate by the chance of reaching a verdict. |

The fuzzer updates its scores after each round using outcomes from its own selections. Within a model and seed, strategies can share an answer and review when they select the same test. The three selection seeds were `2026120601`, `2026120602` and `2026120603`.

**Verification.** The checker resolves the actual API and tries to bind the generated arguments to the target release's signature. After a rejection, it searches the knowledge base and available releases in a frozen PyPI index for a compatible version. DeepSeek V4 Pro reviews candidate positives using the prompt, generated call and source from both releases. A finding requires the same call to be incompatible with the target release and compatible with a different published release.

**Counting.** Either answer in a task pair can yield a finding. A negative signal for the selected change requires both answers to support a negative verdict for that API and release pair. Cases with insufficient evidence remain unresolved. Within a run, a finding counts once per package, resolved API and pair of releases, regardless of which release was requested.

<details>
<summary>Run configuration</summary>

Claude Opus 5.5 generated most new tasks. Opus 5 generated some late in Astra seed 1. Within each model, seed and round, all strategies shared the same answer limit. Some resumed runs retained 4,096-token rounds before moving to 8,192. All seed-3 runs used 8,192 throughout. Astra and Argon seed 3 also counted truncations when estimating how often a test yields a verdict.

</details>

## Astra ablations

Each variant removes one design choice with the same three GPT-6.2 Astra seeds and 800-pair budget per run.

![Astra ablations by component. Removing similar-change feedback produces the lowest discovery count. Removing verdict weighting produces the highest share of unresolved selections.](figures/astra-ablations.png)

*The left panel averages findings across the three seeds. The right panel counts unresolved selections out of 2,400 for each variant.*

Removing feedback between similar changes reduced discoveries in every seed. Weighting by the chance of a verdict reduced unresolved selections from **43.5% to 33.1%**. The effect of feedback from the same API and release pair varied across seeds. [Astra ablation data](data/astra-ablations.csv)

<details>
<summary>Findings by seed and unresolved counts</summary>

| Variant | Findings by seed | Mean findings | Unresolved out of 2,400 |
| --- | ---: | ---: | ---: |
| Full feedback | 180 / 144 / 176 | 166.7 | 795 |
| Without feedback between similar change mechanisms | 115 / 105 / 87 | 102.3 | 827 |
| Without feedback from related APIs and API history | 146 / 115 / 176 | 145.7 | 784 |
| Without feedback from the same API and release pair | 174 / 159 / 177 | 170.0 | 788 |
| Without weighting by the chance of reaching a verdict | 180 / 140 / 167 | 162.3 | 1,045 |

</details>

## Cross-run coverage

Pooling a strategy's nine runs counts a finding once even if it recurs in several runs. The chart shows how the totals divide between findings seen once and findings seen more than once. [Overlap counts](data/overlap.csv)

![Of the 498 pooled feedback findings, 297 recur in multiple runs. Random testing has 95 recurring findings out of 485. Static ranking has 94 out of 135.](figures/cross-run-overlap.png)

| Strategy | Distinct findings | Distinct APIs | Python packages |
| --- | ---: | ---: | ---: |
| Feedback-guided | 498 | 386 | 101 |
| Random | 485 | 444 | 124 |
| Static ranking | 135 | 106 | 59 |

## Source and runtime checks

Codex checked 114 sampled positive answers across strategies and ablations against released source and replayed selected calls. **109 were supported**, including two with a corrected compatible release. Three were false positives and two remained unresolved. The audit combined a stratified sample of 48 answers, 18 additional answers from seeds 2 and 3, and 48 randomly drawn from the remaining positives. Shared answers counted once.

Excluding ten answers with disputed evidence or results sensitive to the setup preserved all nine wins on the recorded test sequences. The main table uses the original decisions. The `findings_after_exclusions` column records the recount. [Run-level data](data/search-results.csv)

## Recompute the results

Run these commands from the repository root. The first checks the main comparison and calculates the means, ratios and pooled counts. The second redraws all three figures from the supplied data. [uv](https://docs.astral.sh/uv/)

```sh
python3 scripts/summarize.py
uv run scripts/plot_results.py
```

## Earlier client-code example

At this NiceGUI call site, Uvicorn 0.40.0 required `target` and 0.51.0 rejected it. In an earlier completion experiment, Qwen3.5-27B and DeepSeek-Coder-6.7B both kept the argument when asked to use the newer release. [NiceGUI source][nicegui] · [Uvicorn 0.40.0][old] · [Uvicorn 0.51.0][new]

```python
Multiprocess(config, target=Server.instance.run, sockets=[sock]).run()
```

<details>
<summary>Check the release signatures locally</summary>

```sh
uv run --isolated --with 'uvicorn==0.40.0' python examples/check_uvicorn_binding.py
uv run --isolated --with 'uvicorn==0.51.0' python examples/check_uvicorn_binding.py
```

</details>

[nicegui]: https://github.com/zauberzeug/nicegui/blob/4c5375de1d83ba274e5d769ce7caf57293767fcd/nicegui/ui_run.py#L309
[old]: https://github.com/Kludex/uvicorn/blob/0.40.0/uvicorn/supervisors/multiprocess.py
[new]: https://github.com/Kludex/uvicorn/blob/0.51.0/uvicorn/supervisors/multiprocess.py
