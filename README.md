# Feedback-Guided Fuzzing for API Version Hallucinations

**Haolin Shao** · Undergraduate researcher, Software Quality Lab, SUSTech<br>
Advised by Prof. Yepang Liu · June 2026 – present · Manuscript in preparation

An **API version hallucination** occurs when a model generates a call that fails in the requested release but works unchanged in another. In an audit of real Python projects, I found that only **6 of 636 assessable calls** distinguished the two releases we compared. A model could often ignore the requested version and still pass the compatibility check.

I designed and implemented a fuzzer that uses failures from each batch of tests to prioritize similar API changes in the next. I also led the development of the evaluator that checks generated calls against published library code.

## Results

With a budget of 800 test pairs per run, the fuzzer found **2.26× as many distinct version mismatches as random testing** and **2.93× as many as static ranking** on average. It outperformed both baselines in **all nine matched comparisons** across three commercial LLMs and three seeds per model.

![Average findings at 800 test pairs for feedback, random testing and static ranking. GPT-6.2 Astra reached 166.7, 73.0 and 56.7. Claude Fable 5.2 reached 159.3, 63.7 and 53.7. Gemini 4 Argon reached 130.3, 65.3 and 45.7.](figures/comparison.png)

The fuzzer averaged **74.0 findings in 400 test pairs**. Random testing averaged 67.3 in 800 pairs. Pooling the nine feedback runs and removing duplicates yielded **498 distinct cases across 386 APIs in 101 Python packages**.

## Replay a failure

Asked to use `redis==7.4.0`, GPT-6.2 Astra generated this line.

```python
return resolve_driver_info(lib_name=lib_name, lib_version=lib_version)
```

In **7.4.0**, the missing `driver_info` argument raises a `TypeError`. In **7.4.1**, that argument became optional. The same call returns the expected client name and version.

<details>
<summary>Run this example locally</summary>

Use [uv](https://docs.astral.sh/uv/) to run the [same call](examples/check_redis_call.py) in two isolated environments.

```sh
uv run --isolated --with 'redis==7.4.0' python examples/check_redis_call.py
uv run --isolated --with 'redis==7.4.1' python examples/check_redis_call.py
```

</details>

## How feedback guides the search

1. **Pair the tasks.** Each pair asks for the same programming goal under two releases. I curated **5,741 statically screened pairs** covering **2,970 API changes in 284 Python packages**.
2. **Check the call.** The evaluator identifies the API the model actually used. If the target release rejects the call, it searches other releases for a match.
3. **Choose the next tests.** An omitted argument like `driver_info` can raise the priority of other APIs where a parameter changed from required to optional.

[Evaluation and audit](research-note.md) · [Run-level results](data/search-results.csv) · [Recompute the results](research-note.md#recompute-the-results) · [NiceGUI example](research-note.md#earlier-client-code-example)
