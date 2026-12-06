"""End-to-end run of the whole-cell plasticity page on ABF files written by pyabf."""
import numpy as np
import pyabf
from pathlib import Path
from test_ui import loaded
from test_wc_plasticity import vc_sweep


def _abf(tmp_path, name, amp, n):
    sweeps = np.array([vc_sweep(amp=amp, noise=1, seed=k)[1] for k in range(n)], dtype=np.float32)
    path = tmp_path / name
    pyabf.abfWriter.writeABF1(sweeps, str(path), sampleRateHz=20000, units='pA')
    return path.read_bytes()


def test_whole_cell_page_runs_and_exports(tmp_path):
    base, post = _abf(tmp_path, 'base.abf', 100, 12), _abf(tmp_path, 'post.abf', 160, 24)
    app = loaded('8_🔬_Whole_Cell_EPSC_Plasticity.py', [('base.abf', base), ('post.abf', post)])
    assert not app.exception, app.exception
    assert not app.error, [e.value for e in app.error]
    assert len(app.get('download_button')) >= 4
    late = [m for m in app.metric if m.label in ('Amplitude tardive', 'Late amplitude')][0]
    assert 150 <= float(late.value.rstrip(' %')) <= 170
