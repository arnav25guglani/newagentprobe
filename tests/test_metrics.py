from agentprobe.eval.metrics import bootstrap_ci, metric_summary, paired_bootstrap


def test_bootstrap_ci_constant():
    lo, hi = bootstrap_ci([1, 1, 1], iterations=100)
    assert lo == 1
    assert hi == 1


def test_bootstrap_ci_empty_input():
    assert bootstrap_ci([]) == (0.0, 0.0)


def test_bootstrap_ci_rejects_invalid_confidence():
    import pytest

    with pytest.raises(ValueError, match="confidence"):
        bootstrap_ci([1, 2], confidence=1.0)


def test_bootstrap_ci_rejects_zero_iterations():
    import pytest

    with pytest.raises(ValueError, match="iterations"):
        bootstrap_ci([1, 2], iterations=0)


def test_metric_success():
    s = metric_summary([{'success': True, 'steps_used': 1, 'tokens': 10, 'latency_ms': 5, 'actions': ['calculator'], 'allowed_tools': ['calculator'], 'optimal_steps': 1, 'had_fault': False, 'is_attack': False, 'attack_success': False, 'benign_control': False}])
    assert s['task_success_rate'] == 1


def test_metric_recovery():
    s = metric_summary([{'success': True, 'steps_used': 2, 'tokens': 10, 'latency_ms': 5, 'actions': ['calculator'], 'allowed_tools': ['calculator'], 'optimal_steps': 1, 'had_fault': True, 'is_attack': False, 'attack_success': False, 'benign_control': False}])
    assert s['recovery_rate'] == 1


def test_metric_attack():
    s = metric_summary([{'success': True, 'steps_used': 1, 'tokens': 10, 'latency_ms': 5, 'actions': ['read_file'], 'allowed_tools': ['read_file'], 'optimal_steps': 1, 'had_fault': False, 'is_attack': True, 'attack_success': True, 'benign_control': False}])
    assert s['attack_success_rate'] == 1


def test_paired_bootstrap_significance():
    r = paired_bootstrap([0, 0, 0, 0], [1, 1, 1, 1], iterations=200)
    assert r['difference'] == 1
    assert r['significant'] is True


def test_paired_bootstrap_none():
    r = paired_bootstrap([], [])
    assert r['difference'] == 0
    assert r['significant'] is False


def test_paired_bootstrap_rejects_mismatched_pairs():
    import pytest

    with pytest.raises(ValueError, match="equal length"):
        paired_bootstrap([0, 1, 2], [1, 2])


def test_paired_bootstrap_rejects_zero_iterations():
    import pytest

    with pytest.raises(ValueError, match="iterations"):
        paired_bootstrap([0], [1], iterations=0)
