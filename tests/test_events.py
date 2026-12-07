import pytest
import numpy as np
from ephys_analysis import analyze_epsc, analyze_ipsc
from fake_abf import FakeABF


def synthetic_epscs(rate=10000, seconds=10, n=80, seed=0):
    rng=np.random.default_rng(seed)
    t=np.arange(int(seconds*rate))/rate
    y=rng.normal(0,2,len(t))
    for onset in rng.uniform(.2,seconds-.2,n):
        k=t>=onset; tt=t[k]-onset
        y[k]-=rng.uniform(15,40)*(np.exp(-tt/.004)-np.exp(-tt/.0005))
    return FakeABF([y],[np.zeros_like(y)],rate,'pA','mV')


def test_ampa_cutoff_above_nyquist_is_clamped_not_crashing():
    r=analyze_epsc(synthetic_epscs(rate=10000),True,True,20000,3.,True,10.,True,4.)
    assert r['applied_cutoff']==int(.95*10000/2)
    assert r['has_waveforms'] and len(r['valid_ev_iter'])>20


def test_second_pass_factor_is_a_parameter():
    abf=synthetic_epscs()
    strict=analyze_epsc(abf,True,True,2000,3.,True,10.,True,4.,second_pass_factor=1.5)
    loose=analyze_epsc(abf,True,True,2000,3.,True,10.,True,4.,second_pass_factor=.5)
    assert len(strict['valid_ev_iter'])<=len(loose['valid_ev_iter'])


def test_gaba_robust_z_option_detects_events():
    abf=synthetic_epscs(seed=3)
    classic=analyze_ipsc(abf,True,True,2000,False,2.5,True,7.,True,4.,True,1.5)
    robust=analyze_ipsc(abf,True,True,2000,False,2.5,True,7.,True,4.,True,1.5,robust_z=True)
    assert len(robust['valid_ev'])>=len(classic['valid_ev'])>0


def _split(abf, n):
    y = abf._y[0]
    parts = np.array_split(y + np.repeat(np.arange(n) * 50., -(-len(y) // n))[:len(y)], n)  # offsets between sweeps
    return FakeABF(parts, [np.zeros_like(p) for p in parts], abf.dataRate, 'pA', 'mV')


def test_all_sweeps_single_sweep_identical():
    from ephys_analysis import analyze_spontaneous
    abf = synthetic_epscs()
    direct = analyze_epsc(abf, True, True, 2000, 3., True, 10., True, 4.)
    wrapped = analyze_spontaneous('ampa', abf, True, True, 2000, 3., True, 10., True, 4.)
    assert [e['idx'] for e in direct['valid_ev_iter']] == [e['idx'] for e in wrapped['valid_ev_iter']]
    assert wrapped['duration_s'] == len(direct['times']) / direct['fs']


def test_all_sweeps_recovers_events_across_sweeps():
    from ephys_analysis import analyze_spontaneous
    single = synthetic_epscs(seconds=20, n=160, seed=4)
    multi = _split(single, 4)
    one = analyze_spontaneous('ampa', single, True, True, 2000, 3., True, 10., True, 4.)
    first_only = analyze_spontaneous('ampa', multi, True, True, 2000, 3., True, 10., True, 4., sweeps=[0])
    every = analyze_spontaneous('ampa', multi, True, True, 2000, 3., True, 10., True, 4.)
    n_one, n_all = len(one['valid_ev_iter']), len(every['valid_ev_iter'])
    assert abs(n_all - n_one) <= 0.05 * n_one + 2
    assert len(first_only['valid_ev_iter']) < 0.4 * n_all
    assert every['duration_s'] == pytest.approx(20 - 3 * 2 * .02, abs=1e-3)
    freq_one, freq_all = n_one / one['duration_s'], n_all / every['duration_s']
    assert freq_all == pytest.approx(freq_one, rel=.06)
    junction_idx = np.array(every['junctions_s']) * every['fs']
    first_after = [next(e for e in every['valid_ev_iter'] if e['idx'] > j) for j in junction_idx]
    assert all(np.isnan(e['iei']) for e in first_after)
    gaba = analyze_spontaneous('gaba', multi, True, True, 2000, False, 2.5, True, 7., True, 4., True, 1.5)
    assert gaba['sweeps'] == [0, 1, 2, 3] and len(gaba['valid_ev']) > 0


def test_gaba_event_time_and_amplitude_at_the_true_peak():
    """Regression: the correlation used to peak 15 ms after the event, so amplitudes were read on the decay."""
    rate, rng = 10000, np.random.default_rng(9)
    t = np.arange(20 * rate) / rate
    y = rng.normal(0, 1.5, t.size)
    peaks = []
    for onset in np.arange(.5, 19.5, .37):
        k = t >= onset; tt = t[k] - onset
        shape = np.exp(-tt / .015) - np.exp(-tt / .0005)
        y[k] -= 40 * shape / shape.max()
        peaks.append(onset + np.log(.015 / .0005) * .015 * .0005 / (.015 - .0005))
    abf = FakeABF([y], [np.zeros_like(y)], rate, 'pA', 'mV')
    r = analyze_ipsc(abf, True, True, 2000, False, 3., True, 10., True, 50., True, 5., robust_z=True)
    ev = r['valid_ev']
    assert len(ev) >= .9 * len(peaks)
    found = np.array([e['time'] for e in ev])
    offsets = np.array([np.min(np.abs(found - p)) for p in peaks])
    assert np.median(offsets) < .001
    assert np.median([e['amp'] for e in ev]) == pytest.approx(40, rel=.1)
