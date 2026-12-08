"""End-to-end runs of the pharmacology pages on ABF files written by pyabf."""
import numpy as np
import pyabf
from test_ui import loaded
from test_fepsp import field
from test_wc_plasticity import vc_sweep

N = 120
LEVELS = {0: 1.0, 30: 0.8, 60: 0.5, 90: 0.25}   # default cumulative steps at N/4, N/2, 3N/4


def level(k):
    return [v for s, v in LEVELS.items() if k >= s][-1]


def _write(tmp_path, name, sweeps, units):
    path = tmp_path / name
    pyabf.abfWriter.writeABF1(np.array(sweeps, dtype=np.float32), str(path), sampleRateHz=20000, units=units)
    return path.read_bytes()


def _cumulative(app):
    [r for r in app.radio if r.label in ('Protocole', 'Protocol')][0].set_value('Doses cumulées croissantes').run()
    return app


def test_fepsp_cumulative_doses_and_hill_fit(tmp_path):
    sweeps = []
    for k in range(N):
        y = field(amp=level(k), noise=.005, seed=k, stim=.105, rate=20000)[1]
        y[int(.105 * 20000):int(.105 * 20000) + 3] += 3.0          # stimulus artifact
        sweeps.append(y)
    app = loaded('10_💊_Pharmacology_fEPSP.py', [('rec.abf', _write(tmp_path, 'rec.abf', sweeps, 'mV'))])
    assert not app.exception, app.exception
    _cumulative(app)
    assert not app.exception, app.exception
    assert not app.error, [e.value for e in app.error]
    effect = [m for m in app.metric if '10 µM' in m.label][0]
    assert 20 <= float(effect.value.rstrip(' %')) <= 30
    assert any(m.label.startswith('EC50') for m in app.metric)
    assert len(app.get('download_button')) >= 4


def test_whole_cell_single_application_with_washout(tmp_path):
    sweeps = [vc_sweep(amp=100 * (0.4 if 40 <= k < 80 else 1.0), noise=1, seed=k, hold=-30 - (20 if 40 <= k < 80 else 0))[1]
              for k in range(N)]
    app = loaded('9_💊_Pharmacology_WC.py', [('cell.abf', _write(tmp_path, 'cell.abf', sweeps, 'pA'))])
    assert not app.exception, app.exception
    [n for n in app.number_input if n.label == 'Début (sweep)'][0].set_value(40).run()
    [c for c in app.checkbox if c.label.startswith("L’application se termine")][0].check().run()
    [n for n in app.number_input if n.label == 'Début du lavage (sweep)'][0].set_value(80).run()
    assert not app.exception, app.exception
    assert not app.error, [e.value for e in app.error]
    labels = {m.label: m.value for m in app.metric}
    drug = [v for k, v in labels.items() if 'µM' in k][0]
    assert 35 <= float(drug.rstrip(' %')) <= 45
    assert 90 <= float(labels['Lavage'].rstrip(' %')) <= 110
    assert float(labels['Variation de Ihold'].split()[0]) < -10
