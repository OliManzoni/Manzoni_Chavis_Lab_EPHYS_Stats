"""Shared presentation and per-session caches (no shared mutable ABF object)."""
import io
from pathlib import Path
import streamlit as st
from ephys_i18n import install as _install_i18n

_install_i18n()


def session_compute(namespace, signature, compute):
    key = '_ephys_cache_' + namespace
    entry = st.session_state.get(key)
    if entry is None or entry[0] != signature:
        value = compute()  # Failed computations never replace the last successful result.
        st.session_state[key] = (signature, value)
    return st.session_state[key][1]


def _tr(fr, en):
    from ephys_i18n import localize
    return localize(en) if st.session_state.get('global_language', 'Français') != 'Français' else fr


def show_figure(fig, *, key):
    import matplotlib.pyplot as plt
    st.pyplot(fig)
    with st.expander(_tr('Exporter la figure', 'Export figure')):
        fmt = st.selectbox('Format', ['pdf', 'svg', 'png'], key=key+'_format')
        data = io.BytesIO()
        fig.savefig(data, format=fmt, dpi=300, bbox_inches='tight')
        st.download_button(_tr('Télécharger la figure', 'Download figure'), data.getvalue(), file_name=key+'.'+fmt,
                           mime={'pdf':'application/pdf','svg':'image/svg+xml','png':'image/png'}[fmt], key=key+'_download')
    plt.close(fig)


def logo_path():
    return str(Path(__file__).resolve().parent / 'logo_chavis_final.png')


def recording_metadata(prefix, filename):
    with st.expander(_tr('Identifiants pour les statistiques et les exports', 'Identifiers for statistics and exports')):
        condition = st.text_input('Condition', _tr('Groupe 1', 'Group 1'), key=prefix+'_condition')
        animal = st.text_input('Animal_ID', '', key=prefix+'_animal')
        cell = st.text_input('Cell_ID', Path(filename).stem, key=prefix+'_cell_'+filename)
    return {'Condition':condition, 'Animal_ID':animal, 'Cell_ID':cell, 'Source_File':filename}


def export_parameters(settings, *, key):
    import json
    st.download_button(_tr('Télécharger les paramètres de cette analyse', 'Download the settings of this analysis'),
                       json.dumps(settings, ensure_ascii=False, indent=2, default=str),
                       key+'_parameters.json', mime='application/json', key=key+'_parameters')


def warn_if_evoked(abf, identity, lang):
    """Show a warning when a file loaded on a spontaneous-event page looks like an evoked recording."""
    import streamlit as st
    from ephys_analysis import looks_evoked
    found = session_compute('evoked_check', identity, lambda: looks_evoked(abf))
    if found:
        stim_s, n = found
        fr = lang == 'Français'
        st.warning(
            f"**Ce fichier ressemble à un enregistrement évoqué**, pas à une activité spontanée : ses {n} sweeps ont un "
            f"artefact de stimulation au même moment ({stim_s*1000:.1f} ms). Les « événements » détectés ici seraient surtout "
            "les stimulations. Pour des fEPSP, utilisez la page Plasticité synaptique (LTP/LTD) ; pour des EPSC évoqués, "
            "la page Plasticité des EPSC en cellule entière."
            if fr else
            f"**This file looks like an evoked recording**, not spontaneous activity: its {n} sweeps share a stimulus "
            f"artifact at the same time ({stim_s*1000:.1f} ms). The 'events' detected here would mostly be the stimuli. "
            "For fEPSPs use the Synaptic plasticity (LTP/LTD) page; for evoked EPSCs, the Whole-cell EPSC plasticity page.")
