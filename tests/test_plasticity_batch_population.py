"""Batch analysis of plasticity pairs and the population page, end to end."""
import io
import numpy as np
import pandas as pd
import pyabf
from streamlit.testing.v1 import AppTest
from test_fepsp import field
from test_wc_plasticity import vc_sweep

SCRIPT = r'''
import sys, pathlib, streamlit as st
from streamlit.delta_generator import DeltaGenerator
sys.path.insert(0, str(pathlib.Path({root!r})))
class Upload(bytes):
    def __new__(cls, name, payload):
        obj = super().__new__(cls, payload); obj.name = name; return obj
    def getvalue(self): return bytes(self)
groups = {groups!r}
def uploader(*a, **kw):
    key = kw.get('key', '')
    for k, files in groups.items():
        if key.endswith(k):
            return [Upload(n, open(p, 'rb').read()) for n, p in files]
    return None
st.file_uploader = uploader
DeltaGenerator.file_uploader = lambda self, *a, **kw: uploader(*a, **kw)
st.session_state.global_language = 'Français'
exec(compile(open(pathlib.Path({root!r}) / {page!r}, encoding='utf-8').read(), {page!r}, 'exec'))
'''


def _run(page, groups, tmp_path):
    import pathlib
    root = str(pathlib.Path(__file__).resolve().parents[1])
    script = SCRIPT.format(root=root, groups=groups, page=page)
    return AppTest.from_string(script, default_timeout=120)


def _write(tmp_path, name, sweeps, units):
    path = tmp_path / name
    pyabf.abfWriter.writeABF1(np.array(sweeps, dtype=np.float32), str(path), sampleRateHz=20000, units=units)
    return (name, str(path))


def test_fepsp_batch_and_population(tmp_path):
    base, post = [], []
    for cell, gain in enumerate((1.5, 1.2)):
        base.append(_write(tmp_path, f'c{cell}_b.abf', [field(amp=1., noise=.005, seed=k, stim=.105)[1] for k in range(12)], 'mV'))
        post.append(_write(tmp_path, f'c{cell}_p.abf', [field(amp=gain, noise=.005, seed=50 + k, stim=.105)[1] for k in range(30)]
                           + [field(amp=0., noise=.005, seed=90 + k, stim=.105)[1] for k in range(5)], 'mV'))
    app = _run('5_📦_Batch_Analysis.py', {'fepsp_base': base, 'fepsp_post': post}, tmp_path)
    app.run()
    app.selectbox[0].set_value('Plasticité fEPSP (paires baseline/post)').run()
    for ni in app.number_input:
        if ni.label == 'Fenêtre tardive (min) : début': ni.set_value(12.)
        if ni.label == 'Fenêtre tardive (min) : fin': ni.set_value(15.)
    app.run()
    [b for b in app.button if b.label == 'Analyser les paires'][0].click().run()
    assert not app.exception, app.exception
    assert not app.error, [e.value for e in app.error]
    summary = app.dataframe[-1].value
    late = summary.set_index('Cell_ID').Late_Slope_pct
    assert abs(late['c0_b'] - 150) < 5 and abs(late['c1_b'] - 120) < 5
    sweeps_csv = [d for d in app.get('download_button') if 'Sweeps de toutes' in d.proto.label]
    assert sweeps_csv


def test_wc_batch_runs(tmp_path):
    base = [_write(tmp_path, 'w_b.abf', [vc_sweep(amp=100, noise=1, seed=k)[1] for k in range(12)], 'pA')]
    post = [_write(tmp_path, 'w_p.abf', [vc_sweep(amp=180, noise=1, seed=40 + k)[1] for k in range(30)], 'pA')]
    app = _run('5_📦_Batch_Analysis.py', {'wc_base': base, 'wc_post': post}, tmp_path)
    app.run()
    app.selectbox[0].set_value('Plasticité EPSC en cellule entière (paires)').run()
    app.radio[1].set_value('Fenêtre et amplitude communes').run()  # ABF1 files carry no command waveform
    for ni in app.number_input:
        if ni.label == 'Fenêtre tardive (min) : début': ni.set_value(8.)
        if ni.label == 'Fenêtre tardive (min) : fin': ni.set_value(10.)
    app.run()
    [b for b in app.button if b.label == 'Analyser les paires'][0].click().run()
    assert not app.exception, app.exception
    summary = app.dataframe[-1].value
    assert abs(summary.Late_Amp_pct.iloc[0] - 180) < 6
    assert abs(summary.Baseline_Rs_MOhm.iloc[0] - 15) < 1.5


def test_population_page(tmp_path):
    rows = []
    for animal, cells in (('A1', 2), ('A2', 1)):
        for c in range(cells):
            for t in np.arange(-5, 20, 1/3):
                rows.append(dict(Condition='WT', Animal_ID=animal, Cell_ID=f'{animal}c{c}', Time_min=t,
                                 Slope_norm=100 if t <= 0 else 150, Amp_norm=100))
    path = tmp_path / 'all_Sweeps.csv'
    pd.DataFrame(rows).to_csv(path, index=False)
    app = _run('6_📈_Averaged_Curves.py', {'pop_ltp_files': [('all_Sweeps.csv', str(path))]}, tmp_path)
    app.run()
    app.radio[0].set_value('Cinétiques de plasticité').run()
    assert not app.exception, app.exception
    assert not app.error, [e.value for e in app.error]
    summary = app.dataframe[-1].value
    assert summary.N.max() == 2
    assert abs(summary.loc[summary.Time_min > 1, 'Mean'].mean() - 150) < 1e-6
