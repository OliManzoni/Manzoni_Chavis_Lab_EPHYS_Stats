import numpy as np
import pytest
from ephys_plasticity import fepsp_measure, fepsp_slope, analyze_fepsp_pair, normalize_columns, bin_columns

RATE = 20000


def field(amp=1.0, fv=0.3, noise=0.0, seed=0, stim=.1, negative=True, rate=RATE):
    """Synthetic fEPSP: fibre volley at +1.5 ms, then a linear 2 ms rise and exponential decay."""
    t = np.arange(int(.25 * rate)) / rate
    y = np.zeros_like(t)
    dt = t - (stim + .003)
    rise = (dt >= 0) & (dt < .002)
    y[rise] = amp * dt[rise] / .002
    y[dt >= .002] = amp * np.exp(-(dt[dt >= .002] - .002) / .008)
    volley = fv * np.exp(-((t - (stim + .0015)) / .0003) ** 2)
    y = y + volley
    y += np.random.default_rng(seed).normal(0, noise, t.size)
    return t, (-y if negative else y), volley * (-1 if negative else 1)


def test_slope_20_80_on_linear_rise():
    t, y, _ = field(fv=0)
    r = fepsp_measure(t, y, (.05, .095), (.102, .13))
    assert r['Amp_raw'] == pytest.approx(1.0, rel=1e-3)
    assert r['Slope_raw'] == pytest.approx(0.5, rel=.01)  # 1 mV over 2 ms


def test_fibre_volley_does_not_enter_slope_and_is_measured_on_raw():
    t, y, volley = field(fv=.3)
    synaptic = y - volley  # what the CNQX subtraction leaves
    r = fepsp_measure(t, synaptic, (.05, .095), (.1025, .13), raw=y, fv_win=(.1005, .1025))
    assert r['Slope_raw'] == pytest.approx(.5, rel=.01)
    assert r['FV_raw'] == pytest.approx(.3, rel=.02)


def test_positive_polarity_and_noise():
    t, y, _ = field(negative=False, noise=.01, seed=2)
    r = fepsp_measure(t, y, (.05, .095), (.102, .13), negative=False)
    assert r['Slope_raw'] == pytest.approx(.5, rel=.05)
    assert r['Amp_raw'] == pytest.approx(1., rel=.05)


def test_slope_low_sampling_rate_uses_interpolation():
    t, y, _ = field(fv=0, rate=2000)
    r = fepsp_measure(t, y, (.05, .095), (.102, .13))
    assert r['Slope_raw'] == pytest.approx(.5, rel=.1)


def test_slope_nan_without_response():
    t = np.arange(100) / RATE
    assert np.isnan(fepsp_slope(t, np.zeros(100), 50))


def test_full_fepsp_experiment_with_cnqx_subtraction():
    base = [field(amp=1., noise=.01, seed=k)[1] for k in range(20)]
    post = [field(amp=1.5, noise=.01, seed=100 + k)[1] for k in range(40)]
    cnqx = [field(amp=0., noise=.01, seed=200 + k)[1] for k in range(10)]  # volley only
    t = np.arange(len(base[0])) / RATE
    course, template = analyze_fepsp_pair(t, base, post + cnqx, range(40, 50), zero_win=(.05, .095),
                                          peak_win=(.1025, .13), fv_win=(.1005, .1025), sweep_interval_s=30,
                                          induction_min=5)
    assert len(course) == 60
    out, refs = normalize_columns(course, (-10, 0), ['Amp', 'Slope', 'FV'])
    late = out.loc[out.Time_min > 15]
    assert late.Slope_norm.mean() == pytest.approx(150, rel=.03)
    assert late.FV_norm.mean() == pytest.approx(100, rel=.05)
    bins = bin_columns(out, 1., ['Amp', 'Slope'])
    assert {'Slope_m', 'Slope_sem', 'N_sweeps'} <= set(bins.columns)
