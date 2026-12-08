import streamlit as st
from ephys_tutorials import render_beginner_guide

lang = st.session_state.get("global_language", "Français")
english = lang != "Français"

if english:
    st.title("🧠 Chavis-Manzoni Lab — Electrophysiology Analysis Suite")
    st.markdown(
        "Analyze action potentials and intrinsic excitability, spontaneous synaptic events, "
        "synaptic plasticity, and population data from **Axon Binary Format (.abf)** files."
    )
    st.subheader("Choose an analysis")
    st.markdown(
        "- **Synaptic plasticity (LTP/LTD):** fEPSP charge, amplitude, 20–80% slope and fibre volley, time normalization, and sweep-level exports.\n"
        "- **Whole-cell EPSC plasticity:** evoked EPSC amplitude, charge and PPR in voltage clamp, with access-resistance and holding-current monitoring.\n"
        "- **Pharmacology (fEPSP and whole cell):** effect of an agonist or antagonist, single application with washout or cumulative increasing doses with a dose-response curve (EC50/IC50).\n"
        "- **Action potentials and excitability:** intrinsic properties, f-I and I-V curves.\n"
        "- **Spontaneous AMPA / GABA events:** event detection and export.\n"
        "- **Batch analysis:** process multiple ABF files or plasticity recording pairs, summarize by cell, and review the processing log.\n"
        "- **Population curves:** f-I / I-V curves and plasticity time courses averaged by cell or animal, with uncertainty and exportable figures.\n"
        "- **Statistics:** independent or paired groups, mixed models, effect sizes, and multiple-comparison corrections."
    )
    st.info("For population analyses, provide Condition, Animal_ID, and Cell_ID. Figures can be exported as PDF, SVG, or PNG; analysis settings are included with results.")
    with st.expander("Run the app locally"):
        st.code("python -m pip install -r requirements.txt\nstreamlit run streamlit_app.py", language="bash")
else:
    st.title("🧠 Chavis-Manzoni Lab — Suite d’analyse électrophysiologique")
    st.markdown(
        "Analysez les potentiels d’action et l’excitabilité intrinsèque, les événements synaptiques spontanés, "
        "la plasticité synaptique et les données de population à partir de fichiers **Axon Binary Format (.abf)**."
    )
    st.subheader("Choisir une analyse")
    st.markdown(
        "- **Plasticité synaptique (LTP/LTD)** : charge, amplitude, pente 20–80 % et volée de fibres du fEPSP, normalisation temporelle et export par sweep.\n"
        "- **Plasticité des EPSC en cellule entière** : amplitude, charge et PPR des EPSC évoqués en voltage-clamp, avec suivi de la résistance d’accès et du courant de maintien.\n"
        "- **Pharmacologie (fEPSP et cellule entière)** : effet d’un agoniste ou d’un antagoniste, application unique avec lavage ou doses cumulées croissantes avec courbe dose-réponse (EC50/IC50).\n"
        "- **Potentiels d’action et excitabilité** : propriétés intrinsèques, courbes f-I et I-V.\n"
        "- **Événements spontanés AMPA / GABA** : détection et export des événements.\n"
        "- **Traitement par lots** : analyse de plusieurs fichiers ABF ou de paires d’enregistrements de plasticité, résumé par cellule et journal de traitement.\n"
        "- **Courbes de population** : courbes f-I / I-V et cinétiques de plasticité moyennées par cellule ou animal, avec incertitude et figures exportables.\n"
        "- **Statistiques** : groupes indépendants ou appariés, modèles mixtes, tailles d’effet et corrections multiples."
    )
    st.info("Pour les analyses de population, renseignez Condition, Animal_ID et Cell_ID. Les figures s’exportent en PDF, SVG ou PNG ; les paramètres sont joints aux résultats.")
    with st.expander("Démarrage local"):
        st.code("python -m pip install -r requirements.txt\nstreamlit run streamlit_app.py", language="bash")

render_beginner_guide("overview", lang)
