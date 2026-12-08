"""Entry point for the Chavis-Manzoni Lab electrophysiology analysis suite."""

import streamlit as st

from ephys_i18n import LANGUAGES, install, localize

install()

st.set_page_config(page_title="Chavis-Manzoni Lab — Electrophysiology Suite", page_icon="🧠", layout="wide")

language = st.sidebar.selectbox("🌍 Language / Langue / Idioma / Lingua", LANGUAGES, key="global_language")
english = language != "Français"

home_title = localize("Home") if english else "Accueil"
section_title = localize("Electrophysiology analyses") if english else "Analyses électrophysiologiques"
page_titles = {
    "ltp": localize("fEPSP plasticity (LTP/LTD)") if english else "Plasticité fEPSP (LTP/LTD)",
    "wc_ltp": localize("Whole-cell EPSC plasticity") if english else "Plasticité EPSC (cellule entière)",
    "ph_fepsp": localize("fEPSP pharmacology") if english else "Pharmacologie fEPSP",
    "ph_wc": localize("Whole-cell EPSC pharmacology") if english else "Pharmacologie EPSC (cellule entière)",
    "spikes": localize("Action potentials & excitability") if english else "Potentiels d'action et excitabilité",
    "ampa": localize("Spontaneous AMPA events") if english else "Événements spontanés AMPA",
    "gaba": localize("Spontaneous GABA events") if english else "Événements spontanés GABA",
    "batch": localize("Batch analysis") if english else "Traitement par lots",
    "curves": localize("Population curves") if english else "Courbes de population",
    "stats": localize("Statistics & mixed models") if english else "Statistiques et modèles mixtes",
}

pages = {
    home_title: [st.Page("home.py", title=home_title, icon="🏠", default=True)],
    section_title: [
        st.Page("1_📊_LTP_LTD.py", title=page_titles["ltp"], icon="📊"),
        st.Page("8_🔬_Whole_Cell_EPSC_Plasticity.py", title=page_titles["wc_ltp"], icon="🔬"),
        st.Page("10_💊_Pharmacology_fEPSP.py", title=page_titles["ph_fepsp"], icon="💊"),
        st.Page("9_💊_Pharmacology_WC.py", title=page_titles["ph_wc"], icon="💊"),
        st.Page("2_⚡_Spike_Analysis.py", title=page_titles["spikes"], icon="⚡"),
        st.Page("3_🟢_sEPSC_AMPA.py", title=page_titles["ampa"], icon="🟢"),
        st.Page("4_🟣_sIPSC_GABA.py", title=page_titles["gaba"], icon="🟣"),
        st.Page("5_📦_Batch_Analysis.py", title=page_titles["batch"], icon="📦"),
        st.Page("6_📈_Averaged_Curves.py", title=page_titles["curves"], icon="📈"),
        st.Page("7_⚖️_Statistical_Comparison.py", title=page_titles["stats"], icon="⚖️"),
    ],
}

navigation = st.navigation(pages)
navigation.run()
