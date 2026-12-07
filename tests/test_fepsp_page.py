"""End-to-end run of the fEPSP page on ABF files written by pyabf."""
import numpy as np
import pyabf
from test_ui import loaded
from test_fepsp import field


def _abf(tmp_path, name, amps):
    sweeps = np.array([field(amp=a, noise=.005, seed=k, stim=.105)[1] for k, a in enumerate(amps)], dtype=np.float32)
    path = tmp_path / name
    pyabf.abfWriter.writeABF1(sweeps, str(path), sampleRateHz=20000, units='mV')
    return path.read_bytes()


def test_fepsp_page_extracts_slope(tmp_path):
    base = _abf(tmp_path, 'b.abf', [1.] * 20)
    post = _abf(tmp_path, 'p.abf', [1.5] * 45 + [0.] * 5)
    app = loaded('1_📊_LTP_LTD.py', [('b.abf', base), ('p.abf', post)])
    assert not app.exception, app.exception
    button = [b for b in app.button if 'EXTRA' in b.label][0]
    button.click().run()
    assert not app.exception, app.exception
    assert not app.error, [e.value for e in app.error]
    assert len(app.get('download_button')) >= 2
    course = app.session_state['extracted_data']
    ratio = course.loc[course.Phase == 'post', 'Slope_raw'].mean() / course.loc[course.Phase == 'baseline', 'Slope_raw'].mean()
    assert ratio == np.float64(ratio) and abs(ratio - 1.5) < .05
    assert len(course) == 65  # 20 baseline + 45 post sweeps before the CNQX reference


def test_fepsp_page_respects_post_selection_and_time(tmp_path):
    base = _abf(tmp_path, 'b.abf', [1.] * 20)
    post = _abf(tmp_path, 'p.abf', [3.] * 10 + [1.5] * 35 + [0.] * 5)  # 10 wash-in sweeps to exclude
    app = loaded('1_📊_LTP_LTD.py', [('b.abf', base), ('p.abf', post)])
    [n for n in app.number_input if n.label == 'Post: Début'][0].set_value(10).run()
    [b for b in app.button if 'EXTRA' in b.label][0].click().run()
    assert not app.exception and not app.error
    course = app.session_state['extracted_data']
    post_rows = course[course.Phase == 'post']
    assert len(post_rows) == 35 and post_rows.Sweep.min() == 10
    assert post_rows.Charge_raw.max() < 2 * course.loc[course.Phase == 'baseline', 'Charge_raw'].mean() * 1.6
    [n for n in app.number_input if n.label == 'Post: Fin'][0].set_value(46).run()
    assert any('CNQX' in e.value for e in app.error)
