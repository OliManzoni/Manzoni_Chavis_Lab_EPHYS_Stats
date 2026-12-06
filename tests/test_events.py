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
