import pytest

from agentprobe.eval.comparison import compare_episode_outcomes


def episode(task_id, seed, success, variant="react"):
    return {
        "task_id": task_id,
        "variant": variant,
        "seed": seed,
        "success": success,
    }


def test_comparison_pairs_by_task_variant_and_seed_not_list_order():
    run_a = [
        episode("task-1", 0, True),
        episode("task-2", 0, False),
    ]
    run_b = [
        episode("task-2", 0, True),
        episode("task-1", 0, False),
    ]

    result = compare_episode_outcomes(run_a, run_b, iterations=200)

    assert result["matched_episodes"] == 2
    assert result["success_rate_a"] == 0.5
    assert result["success_rate_b"] == 0.5
    assert result["episodes_won_by_a"] == 1
    assert result["episodes_won_by_b"] == 1
    assert result["paired_success"]["difference"] == 0.0


def test_comparison_reports_unmatched_episodes_instead_of_pairing_them():
    run_a = [episode("task-1", 0, True), episode("task-2", 0, False)]
    run_b = [episode("task-1", 0, False), episode("task-3", 0, True)]

    result = compare_episode_outcomes(run_a, run_b, iterations=200)

    assert result["matched_episodes"] == 1
    assert result["unmatched_a"] == 1
    assert result["unmatched_b"] == 1
    assert result["paired_success"]["difference"] == -1.0


def test_comparison_does_not_match_different_variants_or_seeds():
    run_a = [episode("task-1", 0, True, "react")]
    run_b = [
        episode("task-1", 0, False, "plan_execute"),
        episode("task-1", 1, False, "react"),
    ]

    result = compare_episode_outcomes(run_a, run_b, iterations=200)

    assert result["matched_episodes"] == 0
    assert result["unmatched_a"] == 1
    assert result["unmatched_b"] == 2
    assert result["paired_success"]["significant"] is False


def test_comparison_rejects_duplicate_episode_identities():
    run = [episode("task-1", 0, True), episode("task-1", 0, False)]

    with pytest.raises(ValueError, match="duplicate episode identity"):
        compare_episode_outcomes(run, [], iterations=200)


def test_comparison_reports_no_matched_episodes_cleanly():
    result = compare_episode_outcomes(
        [episode("task-a", 0, True)],
        [episode("task-b", 0, False)],
        iterations=200,
    )

    assert result["matched_episodes"] == 0
    assert result["success_rate_a"] == 0.0
    assert result["success_rate_b"] == 0.0
    assert result["paired_success"]["ci95"] == (0.0, 0.0)
