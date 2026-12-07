import numpy as np
import pandas as pd
import pytest
from ephys_plasticity import (detect_test_pulse, measure_sweep, build_time_course,
                             normalize_and_flag, bin_time_course, cell_summary)

RATE = 20000


def vc_sweep(amp=100., amp2=150., rs=15., rm=200., cm_pf=50., dv=-5., hold=-30., noise=0., seed=0):
    t = np.arange(int(.3*RATE))/RATE
    cmd = np.full_like(t, -70.)
    on = (t >= .02) & (t < .07)
    cmd[on] += dv
    i = np.full_like(t, hold)
    rt = rs + rm
    tau = (rs*rm/rt)*1e6 * cm_pf*1e-12
    tt = t[on]-.02
    i[on] += dv/rt*1000 + (dv/rs*1000 - dv/rt*1000)*np.exp(-tt/tau)
    off = t >= .07
    i[off] += -(dv/rs*1000 - dv/rt*1000)*np.exp(-(t[off]-.07)/tau)
    shape = lambda x: np.where(x > 0, np.exp(-x/.008)-np.exp(-x/.001), 0.)
    norm = shape(np.linspace(1e-6, .02, 4000)).max()
    i -= amp*shape(t-.1)/norm + amp2*shape(t-.15)/norm
    i += np.random.default_rng(seed).normal(0, noise, t.size)
    return t, i, cmd


def test_test_pulse_detected_from_command():
    t, _, cmd = vc_sweep()
    start, end, dv = detect_test_pulse(t, cmd)
    assert start == pytest.approx(.02, abs=1e-4) and end == pytest.approx(.07, abs=1e-4)
    assert dv == pytest.approx(-5.)


def test_amplitude_charge_ppr_and_access_resistance():
    t, i, cmd = vc_sweep()
    row = measure_sweep(t, i, cmd, zero_win=(.08, .099), peak_win=(.1, .14), ppr_win=(.15, .19),
                        test_pulse=(.02, .07, None), peak_avg_ms=0.)
    assert row['Amp_raw'] == pytest.approx(100., rel=.01)
    assert row['PPR'] == pytest.approx(1.5, rel=.03)  # residual of EPSC 1 adds a little to EPSC 2
    assert row['Charge_raw'] > 0
    assert row['Rs_MOhm'] == pytest.approx(15., rel=.05)
    assert row['Rt_MOhm'] == pytest.approx(215., rel=.02)
    assert row['Rm_MOhm'] == pytest.approx(200., rel=.03)
    assert row['Ihold_pA'] == pytest.approx(-30., abs=.1)


def test_outward_polarity_gives_positive_amplitude():
    t, i, cmd = vc_sweep()
    row = measure_sweep(t, -i, cmd, zero_win=(.08, .099), peak_win=(.1, .14), inward=False, peak_avg_ms=0.)
    assert row['Amp_raw'] == pytest.approx(100., rel=.01)


def _course(rs_post=15., ltp=1.5):
    base = [measure_sweep(*vc_sweep(noise=2, seed=k), zero_win=(.08, .099), peak_win=(.1, .14),
                          test_pulse=(.02, .07, None)) for k in range(30)]
    post = [measure_sweep(*vc_sweep(amp=100*ltp, rs=rs_post, noise=2, seed=100+k), zero_win=(.08, .099),
                          peak_win=(.1, .14), test_pulse=(.02, .07, None)) for k in range(60)]
    return build_time_course(base, post, sweep_interval_s=20, induction_min=5)


def test_time_course_normalization_binning_and_summary():
    df = _course()
    assert df.Time_min.iloc[29] == 0 and df.Time_min.iloc[30] == pytest.approx(5 + 1/3)
    out, refs = normalize_and_flag(df, (-10, 0))
    assert out.loc[out.Phase.eq('baseline'), 'Amp_norm'].mean() == pytest.approx(100, abs=1e-9)
    bins = bin_time_course(out, 1.)
    assert bins.N_sweeps.max() == 3
    summary = cell_summary(out, (-10, 0), (15, 25), refs)
    assert summary['Late_Amp_pct'] == pytest.approx(150, rel=.05)
    assert summary['Rs_stable'] is True


def test_access_change_is_flagged_and_can_be_excluded():
    df = _course(rs_post=25.)
    out, _ = normalize_and_flag(df, (-10, 0), rs_tolerance_pct=20)
    assert out.loc[out.Phase.eq('post'), 'Rs_flag'].all()
    assert not out.loc[out.Phase.eq('baseline'), 'Rs_flag'].any()
    excluded, refs = normalize_and_flag(df, (-10, 0), exclude_flagged=True)
    assert not excluded.loc[excluded.Phase.eq('post'), 'Included'].any()
    assert cell_summary(excluded, (-10, 0), (15, 25), refs, rs_tolerance_pct=20)['N_sweeps_late'] == 0
    assert cell_summary(out, (-10, 0), (15, 25), _, rs_tolerance_pct=20)['Rs_stable'] is False


def test_missing_epsc_in_reference_raises():
    df = pd.DataFrame({'Time_min': [-1., 0., 1.], 'Amp_raw': [0., 0., 1.], 'Charge_raw': [0., 0., 1.]})
    with pytest.raises(ValueError, match='référence'):
        normalize_and_flag(df, (-1, 0))
