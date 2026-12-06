import numpy as np
import pytest
from ephys_analysis import analyze_spikes, detect_step_window, fit_membrane_tau
from fake_abf import FakeABF


def passive_cell(tau_ms=20., r_mohm=200., rate=20000, start=.1, stop=.6, steps=(-100, -50, -25, 0, 25)):
    t=np.arange(int(.8*rate))/rate
    ys, cs=[], []
    for i in steps:
        c=np.where((t>=start)&(t<stop), float(i), 0.)
        v=np.full_like(t,-70.)
        dv=i*r_mohm/1000  # pA × MΩ → mV
        on=(t>=start)&(t<stop); after=t>=stop
        v[on]+=dv*(1-np.exp(-(t[on]-start)/(tau_ms/1000)))
        v_end=dv*(1-np.exp(-(stop-start)/(tau_ms/1000)))
        v[after]+=v_end*np.exp(-(t[after]-stop)/(tau_ms/1000))
        ys.append(v); cs.append(c)
    return FakeABF(ys, cs, rate, 'mV', 'pA')


def test_step_window_read_from_command():
    start, stop = detect_step_window(passive_cell(start=.05, stop=.45))
    assert start == pytest.approx(.05, abs=1e-4)
    assert stop == pytest.approx(.45, abs=1e-4)


def test_exponential_tau_and_input_resistance_recovered():
    r=analyze_spikes(passive_cell(), 0., 15.)
    assert r['tau_fit'] == pytest.approx(20., rel=.03)
    assert r['tau'] == pytest.approx(20., rel=.05)
    assert r['rin'] == pytest.approx(200., rel=.02)
    assert r['window_s'] == (.1, .6)


def test_custom_window_matches_protocol():
    abf=passive_cell(start=.2, stop=1.)
    abf_long=passive_cell(start=.2, stop=.75)
    r=analyze_spikes(abf_long, 0., 15., window_s=(.2, .75))
    assert r['rin'] == pytest.approx(200., rel=.02)
    with pytest.raises(ValueError, match='couvrir'):
        analyze_spikes(abf, 0., 15., window_s=(.2, 1.))


def test_tau_fit_nan_on_flat_trace():
    assert np.isnan(fit_membrane_tau(np.full(100, -70.), 50, 20000))
