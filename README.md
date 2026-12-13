# Feedback-Guided Fuzzing for API Version Hallucinations

**Haolin Shao** · Undergraduate researcher, Software Quality Lab, SUSTech<br>
Advised by Prof. Yepang Liu · June 2026 – present · Manuscript in preparation

An LLM can call the right Python API with arguments that only work in a different release. I developed a fuzzer that uses the results of earlier tests to decide which API changes to probe next. The evaluator checks the call the model actually wrote against released library code.

[Results and protocol](research-note.md) · [Run-level data](data/search-results.csv) · [Recompute the results](#recompute-the-results) · [Replay a failure](#replay-a-failure)

## How much does feedback help?

With a budget of **800 test pairs per run**, the fuzzer found an average of **152.1 distinct API version mismatches**, compared with 67.3 for random testing and 52.0 for static ranking. That is **2.26×** and **2.93×** as many findings, respectively. Feedback led in **all nine comparisons** across three commercial models and three selection seeds per model.

![Mean cumulative findings over three seeds. The feedback, random and static methods respectively finished at 166.7, 73.0 and 56.7 on GPT-6.2 Astra, 159.3, 63.7 and 53.7 on Claude Fable 5.2, and 130.3, 65.3 and 45.7 on Gemini 4 Argon.](figures/comparison.png)

The multipliers compare **single-run averages**. After removing repeats across all nine feedback runs, the evaluator flagged **498 distinct API and release-pair combinations** involving **386 APIs in 101 Python packages**. These counts come from automated checks and model-assisted review. See the [overlap analysis](research-note.md#cross-run-coverage) and [source and runtime audit](research-note.md#how-reliable-are-the-findings).

## Replay a failure

In the first batch for GPT-6.2 Astra, the task specified `redis==7.4.0`. The model generated this call inside a helper function.

```python
return resolve_driver_info(lib_name=lib_name, lib_version=lib_version)
```

| Installed Python package | Same call, same inputs |
| --- | --- |
| `redis==7.4.0` · requested | Raises `TypeError` because `driver_info` is required. |
| `redis==7.4.1` · comparison | Returns a `DriverInfo` object with the expected client name and version. |

This is the evidence we require for a version hallucination. The requested release rejects the call and another published release accepts it unchanged. To [run the example](examples/check_redis_call.py) in two isolated environments, use [uv](https://docs.astral.sh/uv/). No Redis server or API key is needed.

```sh
uv run --isolated --with 'redis==7.4.0' python examples/check_redis_call.py
uv run --isolated --with 'redis==7.4.1' python examples/check_redis_call.py
```

## Why I built the fuzzer

In an early audit of real projects, only **6 of 636 assessable calls** distinguished the two releases under test. A function's signature could change while the client code never used the affected parameter. This made it hard to tell whether a model had paid attention to the requested version.

I proposed and implemented the adaptive search algorithm and led development of the evaluation framework. Each round has three steps.

1. **Construct paired tasks.** Give the model the same programming goal under two dependency versions. The November 2026 snapshot contains **5,741 statically screened task pairs** covering **2,970 API changes across 284 Python packages**.
2. **Check the generated code.** Resolve the actual API from imports and context. If the target release rejects a call, look for another release that accepts it. Insufficient evidence leaves the result unresolved.
3. **Choose the next batch.** Use outcomes from related tests to prioritize promising changes. For example, a failure after a parameter becomes mandatory can raise the priority of similar changes in other APIs.

## Recompute the results

From the repository root, run the first command with Python 3.10+ to check the reported means, ratios, wins and pooled counts. The second regenerates the figure.

```sh
python3 scripts/summarize.py
uv run scripts/plot_results.py
```

This public artifact contains the December 2026 comparison, aggregate data and two runnable examples. The full fuzzer, task bank and raw model responses remain outside this release. See the [research note](research-note.md) for the audit, limitations and earlier [NiceGUI/Uvicorn example](research-note.md#earlier-client-code-example).
