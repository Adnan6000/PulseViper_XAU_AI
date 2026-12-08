from __future__ import annotations
import importlib.util
from pathlib import Path
import numpy as np
import pandas as pd
import pytest

MODULE = Path(__file__).resolve().parents[2] / '02_AI' / 'SelfEvolution' / 'native_evolution.py'
spec = importlib.util.spec_from_file_location('native_evolution', MODULE)
assert spec is not None and spec.loader is not None
import types
mod = types.ModuleType(spec.name)
spec.loader.exec_module(mod)

def test_offline_exploration_is_not_permission():
    result = mod.evaluate(mod.prepare(mod.sample_data()))
    assert result['edge_established'] is False
    assert result['trading_authorized'] is False
    assert result['candidate_grammar_size'] == 30
    assert 'unstable_selection' in result
    assert 'selection_flag' in result
    assert result['holdout_evaluation'] is not None
    assert 'holdout_mean_atr' in result['holdout_evaluation']
    assert 'test_mean_atr' not in result['holdout_evaluation']

def test_duplicate_timestamp_fails():
    frame = mod.sample_data()
    frame.loc[2, 'time'] = frame.loc[1, 'time']
    with pytest.raises(ValueError, match='INVALID_OR_DUPLICATE'):
        mod.prepare(frame)

def test_insufficient_data_fails():
    with pytest.raises(ValueError, match='INSUFFICIENT'):
        mod.evaluate(mod.prepare(mod.sample_data().head(10)))

def test_candidate_outcomes_do_not_mutate_input():
    frame = mod.sample_data()
    original = frame.copy(deep=True)
    mod.evaluate(mod.prepare(frame))
    pd.testing.assert_frame_equal(frame, original)


def test_momentum_prefix_invariance():
    full_data = mod.prepare(mod.sample_data())
    # Inject a massive future volatility shock after bar 100 to catch any global normalization leakage.
    shocked_data = full_data.copy(deep=True)
    shocked_data.loc[100:, 'high'] = shocked_data.loc[100:, 'high'] + 500.0
    shocked_data.loc[100:, 'low'] = np.maximum(1.0, shocked_data.loc[100:, 'low'] - 500.0)

    full_features = mod.features(full_data)
    shocked_features = mod.features(shocked_data)
    for prefix_len in (20, 100, 300):
        truncated_features = mod.features(full_data.iloc[:prefix_len].copy())
        for name in full_features:
            np.testing.assert_allclose(
                full_features[name][:prefix_len],
                truncated_features[name],
                rtol=0.0,
                atol=1e-12,
            )
    np.testing.assert_allclose(
        full_features['momentum3'][:100],
        shocked_features['momentum3'][:100],
        rtol=0.0,
        atol=1e-12,
    )


def test_train_only_selection_and_single_holdout_evaluation():
    base = mod.prepare(mod.sample_data())
    res_base = mod.evaluate(base)

    # Top candidates must be ranked strictly by train_mean_atr descending.
    train_means = [c['train_mean_atr'] for c in res_base['top_candidates']]
    assert train_means == sorted(train_means, reverse=True)

    # Only the single TRAIN winner is evaluated on holdout.
    for non_winner in res_base['top_candidates'][1:]:
        assert 'holdout_mean_atr' not in non_winner
        assert 'test_mean_atr' not in non_winner

    # Perturbing the holdout window must not alter which candidate is selected on TRAIN.
    split = int(len(base) * 0.65)
    perturbed = base.copy(deep=True)
    perturbed.loc[split:, 'close'] = perturbed.loc[split:, 'close'] + 25.0
    perturbed.loc[split:, 'high'] = perturbed.loc[split:, 'high'] + 25.0
    perturbed.loc[split:, 'low'] = perturbed.loc[split:, 'low'] + 25.0
    res_perturbed = mod.evaluate(perturbed)

    w1 = res_base['holdout_evaluation']
    w2 = res_perturbed['holdout_evaluation']
    assert (w1['feature'], w1['condition'], w1['threshold']) == (
        w2['feature'], w2['condition'], w2['threshold']
    )