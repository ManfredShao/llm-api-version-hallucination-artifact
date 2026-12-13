# Feedback-Guided Fuzzing for API Version Hallucinations

**Haolin Shao** · Undergraduate Researcher, Software Quality Lab, SUSTech<br>
Advised by Prof. Yepang Liu · June 2026 – present · First-author manuscript in preparation

An API version hallucination occurs when a model writes a call that fails in the requested release but works unchanged in another release of the same library. I designed and implemented a fuzzer that uses earlier test results to decide which API changes to probe next, and led the development of an evaluator that checks the generated calls against published releases.

At the same testing budget, the fuzzer found **2.26× as many distinct cases as random testing** and **2.93× as many as static ranking**, averaged across three commercial models and three selection seeds per model.

[Workflow](#how-feedback-guides-the-search) · [Runnable example](#replay-a-failure) · [Results](#results) · [Evaluation protocol and audit](research-note.md)

## Why test the same task under two versions?

I started by reproducing parts of VerComFix and examining calls from real Python projects. Only **6 of 636 assessable calls** distinguished the releases we compared. A call can stay valid across a signature change when it avoids the affected parameter. That observation led me to design code-completion tasks where the API change matters to the programming goal. [Earlier benchmark](https://doi.org/10.1145/3830085)

## How feedback guides the search

![Testing workflow with release evidence flowing from the knowledge base to task generation and verification, and test outcomes returning to the scorer for the next batch.](figures/api-hallucination-testing-workflow.png)

*The blue arrows carry release evidence to the task generator and verifier. The orange arrow returns each batch's outcomes to the scorer.*

1. **Index APIs and identify changes.** The knowledge base records callable paths, parameter signatures and source locations for published Python releases. Comparing signatures yields a pool of **4,704 API changes** for the commercial study.
2. **Generate and reuse paired tasks.** Each pair asks for the same programming goal under two releases. The generator sees release evidence and varies the setting from direct use to integration with other APIs. I curated a task-bank snapshot of **5,741 statically screened pairs**, covering **2,970 changes in 284 Python packages**.
3. **Verify the call the model wrote.** The evaluator resolves the actual API from imports and code context, then checks argument binding in the requested release. When the check rejects a call, the evaluator uses the knowledge base and a frozen PyPI index to look for a compatible release. An LLM reviewer checks candidate mismatches against the source of both releases. Inconclusive cases remain unresolved.
4. **Rank the next batch.** The initial ranking uses change frequency, signature change magnitude and release recency. After each batch, the algorithm updates scores using outcomes from the same API and release pair, similar edits across APIs, other APIs in the same module, and other changes to the same API. It prioritizes tests likely to expose a mismatch and yield enough evidence for a verdict.

## Replay a failure

GPT-6.2 Astra was asked to complete a helper using `redis==7.4.0`. It generated this line.

```python
return resolve_driver_info(lib_name=lib_name, lib_version=lib_version)
```

| Release | Result of running the same call |
| --- | --- |
| `redis==7.4.0` · requested | Raises `TypeError` because `driver_info` is required. |
| `redis==7.4.1` · compatible | Returns the expected client name and version because `driver_info` can be omitted. |

<details>
<summary>Run the Redis example locally</summary>

The example uses only the Python package. [Script](examples/check_redis_call.py) · [uv](https://docs.astral.sh/uv/)

```sh
uv run --isolated --with 'redis==7.4.0' python examples/check_redis_call.py
uv run --isolated --with 'redis==7.4.1' python examples/check_redis_call.py
```

</details>

## Results

I compared feedback-guided fuzzing, uniform random testing and fixed static ranking on **GPT-6.2 Astra, Claude Fable 5.2 and Gemini 4 Argon**. Each model used three selection seeds and each strategy received **800 test pairs per run**. The experiment runner recorded selections, model outputs and release evidence by batch, so interrupted runs could resume from saved checkpoints.

![Mean cumulative findings by test-pair budget for GPT-6.2 Astra, Claude Fable 5.2 and Gemini 4 Argon. The feedback curve ends above both baselines for all three models.](figures/comparison.png)

- **Yield.** Feedback averaged **152.1 distinct findings per run**, compared with 67.3 for random testing and 52.0 for static ranking. It led in all nine model–seed comparisons. At **400 pairs**, it averaged 74.0 findings and had already surpassed random testing's 800-pair average.
- **Coverage.** After deduplicating across the nine feedback runs by package, resolved API and release pair, the evaluator flagged **498 distinct cases across 386 APIs in 101 Python packages**.
- **Ablations.** In GPT-6.2 Astra runs, removing feedback shared between APIs with similar changes reduced findings from **166.7 to 102.3** per run on average. Giving more weight to tests likely to yield a verdict reduced unresolved pairs from **43.5% to 33.1%**.

[Run-level results](data/search-results.csv) · [Round-by-round counts](data/discovery-curves.csv) · [Source and runtime audit](research-note.md#source-and-runtime-checks)

## Recompute the results

Run these commands from the repository root to check the aggregate results and regenerate the chart.

```sh
python3 scripts/summarize.py
uv run scripts/plot_results.py
```

[Evaluation protocol](research-note.md) · [Earlier NiceGUI/Uvicorn case](research-note.md#earlier-client-code-example)
