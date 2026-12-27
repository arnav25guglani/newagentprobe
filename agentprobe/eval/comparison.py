"""Matched episode comparisons for benchmark runs."""
from __future__ import annotations

from collections.abc import Iterable, Mapping
from typing import Any

from agentprobe.eval.metrics import paired_bootstrap


def compare_episode_outcomes(
    episodes_a: Iterable[Mapping[str, Any]],
    episodes_b: Iterable[Mapping[str, Any]],
    iterations: int = 5000,
    seed: int = 11,
) -> dict[str, Any]:
    """Compare success outcomes using task, variant, and seed as the pair key.

    Episodes without a counterpart are reported but excluded from the paired
    bootstrap. Duplicate keys are rejected because choosing one arbitrarily
    would make the comparison dependent on database ordering.
    """
    def index_episodes(episodes: Iterable[Mapping[str, Any]], run_name: str):
        indexed = {}
        for episode in episodes:
            key = (episode["task_id"], episode["variant"], episode["seed"])
            if key in indexed:
                raise ValueError(f"{run_name} contains duplicate episode identity: {key}")
            indexed[key] = bool(episode["success"])
        return indexed

    indexed_a = index_episodes(episodes_a, "run_a")
    indexed_b = index_episodes(episodes_b, "run_b")

    matched_keys = sorted(indexed_a.keys() & indexed_b.keys())
    values_a = [int(indexed_a[key]) for key in matched_keys]
    values_b = [int(indexed_b[key]) for key in matched_keys]

    paired_result = paired_bootstrap(
        values_a, values_b, iterations=iterations, seed=seed
    )
    wins_b = sum(not a and b for a, b in zip(values_a, values_b))
    wins_a = sum(a and not b for a, b in zip(values_a, values_b))
    ties = len(matched_keys) - wins_a - wins_b

    return {
        "matched_episodes": len(matched_keys),
        "unmatched_a": len(indexed_a) - len(matched_keys),
        "unmatched_b": len(indexed_b) - len(matched_keys),
        "success_rate_a": float(sum(values_a) / len(values_a)) if values_a else 0.0,
        "success_rate_b": float(sum(values_b) / len(values_b)) if values_b else 0.0,
        "episodes_won_by_a": wins_a,
        "episodes_won_by_b": wins_b,
        "episodes_tied": ties,
        "paired_success": paired_result,
    }
