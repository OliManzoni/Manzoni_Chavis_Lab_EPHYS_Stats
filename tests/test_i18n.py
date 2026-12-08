"""Spanish and Italian: catalogs, template matching and pages run in each language."""
import json
import re
from pathlib import Path

import pytest

from ephys_i18n import localize, base_language, localize_values, localize_table, LANGUAGES
from test_ui import loaded

ROOT = Path(__file__).resolve().parents[1]
PAGES = ['home.py', '1_📊_LTP_LTD.py', '2_⚡_Spike_Analysis.py', '3_🟢_sEPSC_AMPA.py', '4_🟣_sIPSC_GABA.py',
         '5_📦_Batch_Analysis.py', '6_📈_Averaged_Curves.py', '7_⚖️_Statistical_Comparison.py',
         '8_🔬_Whole_Cell_EPSC_Plasticity.py', '9_💊_Pharmacology_WC.py', '10_💊_Pharmacology_fEPSP.py']


@pytest.mark.parametrize('code', ['es', 'it'])
def test_catalogs_are_complete_and_keep_placeholders(code):
    catalog = json.loads((ROOT / 'i18n' / f'{code}.json').read_text(encoding='utf-8'))
    other = json.loads((ROOT / 'i18n' / ('it' if code == 'es' else 'es') + '.json').read_text(encoding='utf-8')) \
        if False else json.loads((ROOT / 'i18n' / f"{'it' if code == 'es' else 'es'}.json").read_text(encoding='utf-8'))
    assert set(catalog) == set(other)
    for key, value in catalog.items():
        assert value.strip(), key
        assert sorted(re.findall(r'\{\d*\}', key)) == sorted(re.findall(r'\{\d*\}', value)), key


def test_localize_exact_template_and_fallback():
    assert localize('Time (s)', 'Español') == 'Tiempo (s)'
    assert localize('Time (s)', 'Italiano') == 'Tempo (s)'
    assert localize('Time (s)', 'English') == 'Time (s)'
    assert localize('Time (s)', 'Français') == 'Time (s)'
    assert localize('Could not read ABF: bad header', 'Español') == 'No se pudo leer el ABF: bad header'
    assert localize('Stimulation detected at 265.7, 315.7 ms.', 'Italiano') == 'Stimolazione rilevata a 265.7, 315.7 ms.'
    assert localize('not in any catalog', 'Español') == 'not in any catalog'
    assert base_language('Italiano') == 'English' and base_language('Français') == 'Français'
    assert localize_values({'a': 'Time (s)', 'b': 3}, 'Español') == {'a': 'Tiempo (s)', 'b': 3}
    table = localize_table({'t': {'Français': 'Temps', 'English': 'Time (s)'}}, 'Italiano')
    assert table['t']['Italiano'] == 'Tempo (s)'
    assert LANGUAGES == ['Français', 'English', 'Español', 'Italiano']


@pytest.mark.parametrize('language', ['Español', 'Italiano'])
@pytest.mark.parametrize('page', PAGES)
def test_every_page_runs_in_spanish_and_italian(page, language):
    from streamlit.testing.v1 import AppTest
    app = AppTest.from_file(str(ROOT / page), default_timeout=60)
    app.session_state['global_language'] = language
    app.run()
    assert not app.exception, app.exception
    if page != 'home.py':
        assert app.sidebar or app.main


def test_widget_values_stay_language_independent(tmp_path):
    """Choices made in Spanish drive the same logic (options compared by position, not by French/English text)."""
    import numpy as np
    import pyabf
    from test_fepsp import field
    sweeps = []
    for k in range(120):
        y = field(amp=[1.0, .8, .5, .25][min(3, k // 30)], noise=.005, seed=k, stim=.105, rate=20000)[1]
        y[int(.105 * 20000):int(.105 * 20000) + 3] += 3.0
        sweeps.append(y)
    path = tmp_path / 'rec.abf'
    pyabf.abfWriter.writeABF1(np.array(sweeps, dtype=np.float32), str(path), sampleRateHz=20000, units='mV')
    app = loaded('10_💊_Pharmacology_fEPSP.py', [('rec.abf', path.read_bytes())], 'Español')
    assert app.title[0].value.startswith('💊 Farmacología')
    [r for r in app.radio if r.label == 'Protocolo'][0].set_value('Dosis acumuladas crecientes').run()
    assert not app.exception, app.exception
    assert any(m.label.startswith('EC50') for m in app.metric)
