"""Check the public aggregates and reproduce the main results with Python 3.10+."""

import csv
from itertools import product
from pathlib import Path
from statistics import mean

ROOT = Path(__file__).resolve().parents[1]
MODELS = {
    "gpt-6.2-astra": "GPT-6.2 Astra",
    "claude-fable-5-2": "Claude Fable 5.2",
    "gemini-4-argon": "Gemini 4 Argon",
}
SEEDS = (1, 2, 3)
STRATEGIES = ("feedback", "random", "static_only")
BUDGETS = range(50, 801, 50)
BLOCKS = tuple(product(MODELS, SEEDS))
UNITS = ("findings", "apis", "packages")


def read_table(filename, keys, expected):
    table = {}
    with (ROOT / "data" / filename).open(newline="", encoding="utf-8") as source:
        for row in csv.DictReader(source):
            parsed = {k: v if k in ("model", "strategy") else int(v) for k, v in row.items()}
            key = tuple(parsed[k] for k in keys)
            if key in table or any(isinstance(x, int) and x < 0 for x in parsed.values()):
                raise ValueError(f"Duplicate row or negative count in {filename} at {key}")
            table[key] = parsed
    if set(table) != set(expected):
        raise ValueError(f"Missing or unexpected rows in {filename}")
    return table


def load_results():
    ends = read_table("search-results.csv", ("model", "seed", "strategy"),
                      product(MODELS, SEEDS, STRATEGIES))
    curves = read_table("discovery-curves.csv", ("model", "seed", "budget"),
                        product(MODELS, SEEDS, BUDGETS))
    frequencies = range(1, len(BLOCKS) + 1)
    overlap = read_table("overlap.csv", ("strategy", "runs_per_item"),
                         product(STRATEGIES, frequencies))

    for (model, seed, arm), row in ends.items():
        series = [curves[model, seed, b][arm] for b in BUDGETS]
        if (row["budget"] != BUDGETS[-1] or row["unresolved_actions"] > row["budget"]
                or series != sorted(series) or series[-1] != row["findings"]
                or row["findings_after_exclusions"] > row["findings"]
                or not row["packages"] <= row["apis"] <= row["findings"]):
            raise ValueError(f"Inconsistent results for {model}, seed {seed}, {arm}")

    pooled = {}
    for arm in STRATEGIES:
        for unit in UNITS:
            counts = [overlap[arm, n][unit] for n in frequencies]
            # An item found in n runs contributes n times to the sum of endpoints.
            if sum(n * count for n, count in zip(frequencies, counts)) != sum(
                ends[m, s, arm][unit] for m, s in BLOCKS
            ):
                raise ValueError(f"Overlap does not match endpoints for {arm}, {unit}")
            pooled[arm, unit] = sum(counts)
    return ends, curves, pooled


def main():
    ends, _, pooled = load_results()
    print("Mean findings per run at 800 test pairs")
    print(f"{'Model':<21} {'Feedback':>9} {'Random':>9} {'Static':>9}")
    for model, name in MODELS.items():
        values = [mean(ends[model, s, arm]["findings"] for s in SEEDS) for arm in STRATEGIES]
        print(f"{name:<21}" + "".join(f"{v:10.1f}" for v in values))

    averages = {a: mean(ends[m, s, a]["findings"] for m, s in BLOCKS) for a in STRATEGIES}
    print(f"{'Overall':<21}" + "".join(f"{v:10.1f}" for v in averages.values()))
    for baseline in STRATEGIES[1:]:
        print(f"Feedback / {baseline} = {averages['feedback'] / averages[baseline]:.2f}x")

    for field in ("findings", "findings_after_exclusions"):
        wins = sum(
            ends[m, s, "feedback"][field] > max(ends[m, s, a][field] for a in STRATEGIES[1:])
            for m, s in BLOCKS
        )
        print(f"Feedback beats both baselines ({field}) in {wins}/{len(BLOCKS)} comparisons")

    print("\nDistinct items across all nine runs per strategy")
    print(f"{'Strategy':<21} {'Findings':>9} {'APIs':>9} {'Packages':>9}")
    for arm in STRATEGIES:
        print(f"{arm:<21}" + "".join(f"{pooled[arm, u]:10}" for u in UNITS))


if __name__ == "__main__":
    main()
