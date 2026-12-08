"""Pharmacology: global sweep table, phases, steady-state windows, Hill fit."""
import datetime as dt
from types import SimpleNamespace
import numpy as np
import pytest
from ephys_pharmacology import (sweep_table, validate_protocol, assign_phases, phase_windows, summarize_phases,
                                normalize_to_baseline, hill, fit_hill, cell_summary)


def fake(n, start_min, interval=10.0):
    return SimpleNamespace(sweepCount=n, sweepIntervalSec=interval, sweepLengthSec=1.0,
                           abfDateTime=dt.datetime(2026, 1, 1, 10) + dt.timedelta(minutes=start_min))


def test_files_are_ordered_by_start_time_and_gaps_kept():
    table = sweep_table([(fake(6, 10), 'b.abf'), (fake(12, 0), 'a.abf')])
    assert list(table.File[:12]) == ['a.abf'] * 12 and table.Global.tolist() == list(range(18))
    assert table.Time_abs_min.iloc[12] == pytest.approx(10.0)  # real gap: 12 sweeps = 2 min, file b starts at 10 min


def test_protocol_validation():
    assert validate_protocol([(10, 1.0)], None, 60) is None
    assert validate_protocol([(10, 1.0), (30, 3.0)], 50, 60) is None
    assert validate_protocol([(10, 3.0), (30, 1.0)], None, 60)          # decreasing doses
    assert validate_protocol([(30, 1.0), (10, 3.0)], None, 60)          # unordered sweeps
    assert validate_protocol([(10, 1.0)], 5, 60)                        # washout before the drug
    assert validate_protocol([(0, 1.0)], None, 60)                      # no baseline


def test_cumulative_doses_summary_and_fit():
    table = sweep_table([(fake(120, 0), 'r.abf')])
    steps = [(30, 0.1), (60, 1.0), (90, 10.0)]
    df = assign_phases(table, steps, washout=None)
    true = {'baseline': 100.0, 'dose 1': 80.0, 'dose 2': 50.0, 'dose 3': 25.0}
    rng = np.random.default_rng(0)
    df['Amp'] = [true[p] + rng.normal(0, 1) for p in df.Phase]
    df['Ihold'] = np.where(df.Phase == 'baseline', -20.0, -50.0)
    df['Included'] = True
    windows = phase_windows(df, 3.0)
    assert [w[0] for w in windows] == ['baseline', 'dose 1', 'dose 2', 'dose 3']
    assert all(w[4] == 18 for w in windows[:3])                     # last 3 min at 10 s per sweep
    phases = summarize_phases(df, ['Amp', 'Ihold'], windows, absolute=('Ihold',))
    assert np.allclose(phases.Amp_pct, [100, 80, 50, 25], atol=1.5)
    assert phases.Ihold_change.tolist()[1] == pytest.approx(-30)
    assert df.loc[df.Global == 30, 'Time_min'].iloc[0] == 0
    norm = normalize_to_baseline(df, ['Amp'], (windows[0][2], windows[0][3]))
    assert norm.Amp_norm[df.Phase == 'dose 2'].mean() == pytest.approx(50, abs=1)
    row = cell_summary(phases, ['Amp'], 'Baclofen', 'µM')
    assert row['10µM_Amp_pct'] == pytest.approx(25, abs=1) and row['Drug'] == 'Baclofen'


def test_hill_fit_recovers_parameters():
    c = np.array([0.03, 0.1, 0.3, 1, 3, 10, 30])
    y = hill(c, 1.0, 1.2, 20.0)
    fit = fit_hill(c, y)
    assert fit['EC50'] == pytest.approx(1.0, rel=.02) and fit['Hill'] == pytest.approx(1.2, rel=.03)
    assert fit['Emax_pct'] == pytest.approx(20, abs=.5) and fit['R2'] > .999
    assert fit_hill([1, 10], [80, 40]) is None


def test_washout_phase():
    table = sweep_table([(fake(90, 0), 'r.abf')])
    df = assign_phases(table, [(30, 5.0)], washout=60)
    assert set(df.Phase) == {'baseline', 'dose 1', 'washout'}
    assert [w[0] for w in phase_windows(df, 5)] == ['baseline', 'dose 1', 'washout']
