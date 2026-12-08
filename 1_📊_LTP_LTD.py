from ephys_ui import recording_metadata, export_parameters
from ephys_ui import show_figure, logo_path as get_logo_path
from ephys_analysis import read_abf
from ephys_io import digest
from ephys_ui import session_compute
from ephys_plasticity import analyze_fepsp_pair, normalize_columns, bin_columns, detect_cnqx_washin, induction_from_timestamps
import streamlit as st
from ephys_i18n import localize, base_language, localize_values
from ephys_tutorials import render_beginner_guide
import pyabf
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
import tempfile
import os

# --- CONFIGURATION ---

# --- INITIALISATION DE LA MÉMOIRE (SÉCURISÉE) ---
if 'extracted_data' not in st.session_state:
    st.session_state.extracted_data = None

# --- LANGUAGE SELECTION ---
lang = st.session_state.get("global_language", "Français")
render_beginner_guide("ltp", lang)
def tr(fr, en):
    return localize(en, lang) if lang != "Français" else fr

# Translation Dictionary & README Content
T = {
    "English": {
        "lab_title": "Synaptic Plasticity Analysis",
        "lab_subtitle": "Chavis-Manzoni Lab",
        "reactive_note": "Synaptic Plasticity (LTP/LTD) Analysis",
        "loading": "📂 1. Loading",
        "f_base": "Baseline File (.abf)",
        "f_post": "Post File (including CNQX)",
        "protocol": "⏳ 2. Protocol & Analysis",
        "unknown_litter": "Unknown Litter",
        "litter_id": "🧬 Litter ID / Animal",
        "sweep_int": "Sweep interval (s)",
        "induc_dur": "Induction Duration (min)",
        "norm_per": "Normalization Period (min)",
        "ref_start": "Ref. Start",
        "ref_end": "Ref. End",
        "bin_size": "Bin Size (min)",
        "stats": "Statistics (Normalized Plot)",
        "err_bars": "Error Bars:",
        "sweep_sel": "📊 3. Sweep Selection",
        "base_s": "Base: Start",
        "base_e": "Base: End",
        "post_s": "Post: Start",
        "post_e": "Post: End",
        "cnqx_ref": "CNQX Reference",
        "cnqx_s": "CNQX: Start Sweep",
        "cnqx_e": "CNQX: End Sweep",
        "zoom": "🔍 4. Zoom & Inspection",
        "zoom_x": "Zoom Time X (s)",
        "zoom_y": "Zoom Amp Y",
        "measure": "📏 5. Measurement Windows (s)",
        "zero_s": "Zero: Start",
        "zero_e": "Zero: End",
        "peak_s": "fEPSP Peak: Start",
        "peak_e": "fEPSP Peak: End",
        "btn_extract": "🚀 EXTRACT RAW DATA",
        "tabs": ["📌 Inspection", "📉 Raw Dynamics", "📈 Normalized Analysis", "📖 Documentation"],
        "inspect_sub": "Validation (CNQX subtraction included)",
        "trace_cnqx": "CNQX Trace",
        "trace_bsl": "Baseline",
        "trace_post": "Post-Induction",
        "zone_zero": "Zero Zone",
        "zone_peak": "Peak & Area Window",
        "raw_sub": "1. Raw Data (Sweep by Sweep)",
        "amp_raw": "Amplitude (Raw)",
        "charge_raw": "Charge/Area (Raw)",
        "time_min": "Time (min)",
        "induction": "Induction",
        "norm_sub": "2. Normalized Plots",
        "mean_label": "Mean",
        "norm_period_label": "Normalization Period",
        "amp_pct": "Amplitude (% Baseline)",
        "charge_pct": "Charge (% Baseline)",
        "export_header": "Export",
        "export_name": "Export filename:",
        "export_btn": "💾 EXPORT FULL CSV",
        "readme_link": "📖 [View the official README on GitHub](https://github.com/OliManzoni/Manzoni_Chavis_Lab_EPHYS_Stats/blob/main/README.md)",
        "readme_content": """
## 🧬 Synaptic Plasticity Analysis Suite
**Chavis-Manzoni Lab | Preprocessing & Biophysics**

This platform is engineered to standardize the processing of electrophysiological data, transitioning from raw traces (.abf) to publication-ready statistical outputs. It eliminates manual measurement bias by automating the extraction of biophysical parameters and temporal normalization.

### 🔬 Rationale and Core Objectives
In synaptic plasticity research (LTP/LTD), the precision of "Time 0" and the stability of the baseline are paramount. This suite enables:
* **Mitigation of Inter-operator Variability:** The algorithm provides objective peak detection and integral calculations consistently across all recordings.
* **T=0 Standardization:** Automatic alignment based on induction timing to accurately compare maintenance kinetics.
* **Dynamic Scaling:** Normalization relative to a user-defined reference period.

### 📖 User Manual (Workflow)
**1. Data Loading:** Import your Baseline and Post-Induction traces.
**2. Protocol Definition:** The sweep interval is read from the file and the induction duration is prefilled from the recording times of both files (check them). Choose the normalization window (reference period for 100%). The end of the analyzed post sweeps is proposed automatically before the CNQX wash-in (15-sweep margin); check it on the raw dynamics.
**3. Biophysical Analysis:** After subtraction of the mean CNQX trace, the algorithm extracts for every sweep the area (charge), the peak amplitude and the initial slope. For the slope, the 20–80% window is located once on the mean baseline response, then each sweep's slope is fitted by regression in that fixed window (as with fixed cursors in Clampfit). The baseline variability (CV) of each measure is displayed, and a measure with CV > 30% is flagged: on small fEPSPs the slope is often much noisier than the charge. All values are positive whatever the chosen polarity. The fibre volley can be measured on the raw trace (the CNQX subtraction removes it) to check stimulus stability. The charge (area) is the main measure, shown first; amplitude and slope are given alongside.
**4. Normalization and Binning:** Raw data are normalized relative to the baseline mean.
Data points are subsequently grouped into temporal bins (typically 1-minute averages) to suppress stochastic noise and facilitate population-level visualization.

> **Expert Guidance:** Do not overlook visual inspection. Use the interactive plots in the 'Inspection' tab to validate each cell prior to export, ensuring excessive background noise or unstable series resistance does not compromise normalization.
"""
    },
    "Français": {
        "lab_title": "Synaptic Plasticity Analysis",
        "lab_subtitle": "Chavis-Manzoni Lab",
        "reactive_note": "Analyse Synaptic Plasticity (LTP/LTD)",
        "loading": "📂 1. Chargement",
        "f_base": "Fichier Baseline (.abf)",
        "f_post": "Fichier Post (incluant CNQX)",
        "protocol": "⏳ 2. Protocole & Analyse",
        "unknown_litter": "Portée Inconnue",
        "litter_id": "🧬 ID Portée / Animal",
        "sweep_int": "Intervalle sweeps (s)",
        "induc_dur": "Durée Induction (min)",
        "norm_per": "Période de Normalisation (min)",
        "ref_start": "Début Réf.",
        "ref_end": "Fin Réf.",
        "bin_size": "Taille Bin (min)",
        "stats": "Statistiques (Graphe Normalisé)",
        "err_bars": "Barres d'erreur :",
        "sweep_sel": "📊 3. Sélection des Sweeps",
        "base_s": "Base: Début",
        "base_e": "Base: Fin",
        "post_s": "Post: Début",
        "post_e": "Post: Fin",
        "cnqx_ref": "Référence CNQX",
        "cnqx_s": "CNQX: Début Sweep",
        "cnqx_e": "CNQX: Fin Sweep",
        "zoom": "🔍 4. Zoom & Inspection",
        "zoom_x": "Zoom Temps X (s)",
        "zoom_y": "Zoom Amp Y",
        "measure": "📏 5. Fenêtres de Mesure (s)",
        "zero_s": "Zéro: Début",
        "zero_e": "Zéro: Fin",
        "peak_s": "fEPSP Pic: Début",
        "peak_e": "fEPSP Pic: Fin",
        "btn_extract": "🚀 EXTRAIRE LES DONNÉES BRUTES",
        "tabs": ["📌 Inspection", "📉 Dynamique Brute", "📈 Analyse Normalisée", "📖 Documentation"],
        "inspect_sub": "Validation (Soustraction CNQX incluse)",
        "trace_cnqx": "Trace CNQX",
        "trace_bsl": "Baseline",
        "trace_post": "Post-Induction",
        "zone_zero": "Zone Zéro",
        "zone_peak": "Fenêtre Pic & Aire",
        "raw_sub": "1. Données Brutes (Sweep par Sweep)",
        "amp_raw": "Amplitude (Brute)",
        "charge_raw": "Charge/Aire (Brute)",
        "time_min": "Temps (min)",
        "induction": "Induction",
        "norm_sub": "2. Graphes Normalisés",
        "mean_label": "Moyenne",
        "norm_period_label": "Période de Normalisation",
        "amp_pct": "Amplitude (% Baseline)",
        "charge_pct": "Charge (% Baseline)",
        "export_header": "Exportation",
        "export_name": "Nom du fichier à exporter :",
        "export_btn": "💾 EXPORTER CSV COMPLET",
        "readme_link": "📖 [Consulter le README officiel sur GitHub](https://github.com/OliManzoni/Manzoni_Chavis_Lab_EPHYS_Stats/blob/main/README.md)",
        "readme_content": """
## 🧬 Synaptic Plasticity Analysis Suite
**Chavis-Manzoni Lab | Preprocessing & Biophysics**

Cette plateforme a été conçue pour standardiser le traitement des données d'électrophysiologie, de la trace brute (.abf) aux statistiques prêtes pour la publication. Elle permet de s'affranchir des biais de mesure manuelle en automatisant l'extraction des paramètres biophysiques et la normalisation temporelle.

### 🔬 Pourquoi utiliser cette application ?
En recherche sur la plasticité synaptique (LTP/LTD), la précision du "Temps 0" et la stabilité de la ligne de base sont cruciales. Cette application permet de :
* **Éviter la variabilité inter-opérateur :** L'algorithme détecte les pics et calcule les intégrales (charge) de la même manière pour chaque cellule.
* **Standardiser le T=0 :** Calage automatique de l'induction pour comparer les cinétiques de maintenance.
* **Gérer les échelles :** Normalisation dynamique par rapport à une période de référence définie par l'utilisateur.

### 📖 Manuel de l'Utilisateur (Workflow)
**1. Chargement des données :** Importez votre trace de contrôle (Baseline) et votre trace post-induction.
**2. Définition du Protocole :** L'intervalle entre sweeps est lu dans le fichier et la durée d'induction est préremplie à partir des heures d'enregistrement des deux fichiers (à vérifier). Choisissez la période de référence 100 %. La fin des sweeps post analysés est proposée automatiquement avant l'arrivée du CNQX (marge de 15 sweeps) ; vérifiez-la sur la dynamique brute.
**3. Analyse Biophysique :** Après soustraction de la trace CNQX moyenne, l'algorithme extrait pour chaque sweep l'aire (charge), l'amplitude au pic et la pente initiale. Pour la pente, la fenêtre 20–80 % est repérée une fois sur la réponse moyenne de baseline, puis la pente de chaque sweep est ajustée par régression dans cette fenêtre fixe (comme des curseurs fixes dans Clampfit). La variabilité de chaque mesure en baseline (CV) est affichée et une mesure dont le CV dépasse 30 % est signalée : sur de petits fEPSP, la pente est souvent bien plus bruitée que la charge. Toutes les valeurs sont positives, quelle que soit la polarité choisie. La volée de fibres peut être mesurée sur la trace brute (la soustraction CNQX la supprime) pour vérifier la stabilité de la stimulation. La charge (aire) est la mesure principale, affichée en premier ; l'amplitude et la pente sont fournies à côté.
**4. Normalisation et Binning :** Les données brutes sont normalisées par rapport à la moyenne de la baseline.
Les points sont ensuite regroupés par bins temporels pour lisser le bruit stochastique et faciliter la visualisation.

> **Une petite astuce :** Ne négligez pas l'inspection visuelle ! Même si l'algorithme est robuste, une trace avec un bruit de fond excessif ou un accès série instable peut fausser votre normalisation. Utilisez les graphiques interactifs pour valider chaque cellule.
"""
    }
}[base_language(lang)]
T = localize_values(T, lang)

# --- EN-TÊTE INSTITUTIONNEL ---
col_l, col_r = st.columns([2, 5]) 
with col_l:
    try: st.image(get_logo_path(), width=360) 
    except Exception: st.info("Chavis-Manzoni Lab")
with col_r:
    st.markdown(f"# {T['lab_title']}")
    st.markdown(f"### {T['lab_subtitle']}")
    st.markdown(f"#### *{T['reactive_note']}*")
    st.markdown(T['readme_link']) # <-- LIEN DIRECT SOUS LE TITRE PRINCIPAL

st.divider()

# --- BARRE LATÉRALE ---
st.sidebar.markdown(T['readme_link']) # <-- LIEN DIRECT DANS LA BARRE LATÉRALE
st.sidebar.divider()

st.sidebar.header(T['loading'])
f_base = st.sidebar.file_uploader(T['f_base'], type=['abf'])
f_post = st.sidebar.file_uploader(T['f_post'], type=['abf'])

if f_base and f_post:
    metadata = recording_metadata('ltp', f_base.name)
    identity_b, identity_p = digest(f_base.getvalue()), digest(f_post.getvalue())
    try:
        abf_b = session_compute('ltp_baseline', identity_b, lambda: read_abf(f_base.getvalue()))
        abf_p = session_compute('ltp_post', identity_p, lambda: read_abf(f_post.getvalue()))
    except Exception as exc:
        st.error(tr(f'Lecture ABF impossible : {exc}', f'Could not read ABF: {exc}')); st.stop()
    if abf_b.dataRate != abf_p.dataRate or abf_b.sweepPointCount != abf_p.sweepPointCount:
        st.error(tr('Baseline et post doivent avoir la même fréquence et la même longueur de sweep pour la soustraction CNQX.',
                    'Baseline and post must share sampling rate and sweep length for the CNQX subtraction.')); st.stop()

    st.sidebar.header(T['protocol'])
    
    portee_inconnue = st.sidebar.checkbox(T['unknown_litter'], value=False)
    if portee_inconnue:
        id_defaut = tr("Inconnu", "Unknown") + f"_{f_base.name.split('.')[0]}"
        final_portee_id = st.sidebar.text_input(T['litter_id'], value=id_defaut, disabled=True)
    else:
        final_portee_id = st.sidebar.text_input(T['litter_id'], value=metadata.get('Animal_ID') or "WT_L1",
                                                help=tr("Prérempli avec l’Animal_ID des identifiants ; utilisé pour la colonne Portee et le nom du fichier.",
                                                        "Prefilled with the Animal_ID identifier; used for the Portee column and the file name."))

    _interval = float(getattr(abf_b, 'sweepIntervalSec', 0) or 0) or 10.0
    delta_t = st.sidebar.number_input(T['sweep_int'], value=_interval)
    _induction = induction_from_timestamps(abf_b, abf_p, delta_t)
    duree_induction = st.sidebar.number_input(T['induc_dur'], value=round(_induction, 2) if _induction is not None else 10.0,
                                              help=tr("Prérempli à partir des heures d’enregistrement des deux fichiers, quand elles sont cohérentes.",
                                                      "Prefilled from the recording times of both files when they are consistent."))
    
    st.sidebar.subheader(T['norm_per'])
    col_n1, col_n2 = st.sidebar.columns(2)
    norm_start = col_n1.number_input(T['ref_start'], value=-10.0)
    norm_end = col_n2.number_input(T['ref_end'], value=0.0)
    
    bin_min = st.sidebar.number_input(T['bin_size'], value=1.0, step=0.5)
    if delta_t <= 0 or duree_induction < 0 or bin_min <= 0:
        st.error(tr("L'intervalle de sweeps et la taille des bins doivent être positifs ; la durée d'induction ne peut pas être négative.",
                    "Sweep interval and bin size must be positive; induction duration cannot be negative."))
        st.stop()

    st.sidebar.subheader(T['stats'])
    error_type = st.sidebar.radio(T['err_bars'], ["SEM (sweeps)", "SD (sweeps)"])

    st.sidebar.header(T['sweep_sel'])
    c_s1, c_s2 = st.sidebar.columns(2)
    bsl_s = c_s1.number_input(T['base_s'], 0, abf_b.sweepCount-1, 0)
    bsl_e = c_s2.number_input(T['base_e'], 0, abf_b.sweepCount-1, abf_b.sweepCount-1)
    
    c_s3, c_s4 = st.sidebar.columns(2)
    pst_s = c_s3.number_input(T['post_s'], 0, abf_p.sweepCount-1, 0)
    def _post_sweeps():
        out = []
        for i in abf_p.sweepList:
            abf_p.setSweep(i); out.append(np.array(abf_p.sweepY, dtype=float))
        return out
    _washin = session_compute('ltp_washin', identity_p, lambda: detect_cnqx_washin(abf_p.sweepX, _post_sweeps(), (0.03, 0.1), (0.108, 0.14)))
    _post_end_default = max(0, (_washin - 15) if _washin is not None else abf_p.sweepCount - 6)
    pst_e = c_s4.number_input(T['post_e'], 0, abf_p.sweepCount-1, _post_end_default)
    if _washin is not None:
        st.sidebar.info(tr(f"Arrivée du CNQX détectée vers le sweep post {_washin} : « Post : fin » est proposé à {_post_end_default} (marge de 15 sweeps). Vérifiez sur la dynamique brute.",
                           f"CNQX wash-in detected around post sweep {_washin}: “Post: end” is proposed at {_post_end_default} (15-sweep margin). Check the raw dynamics."))

    st.sidebar.subheader(T['cnqx_ref'])
    cnqx_s = st.sidebar.number_input(T['cnqx_s'], 0, abf_p.sweepCount-1, max(0, abf_p.sweepCount-5))
    cnqx_e = st.sidebar.number_input(T['cnqx_e'], 0, abf_p.sweepCount-1, abf_p.sweepCount-1)
    st.sidebar.caption(tr('Les sweeps baseline et post sélectionnés sont ceux analysés et inspectés ; excluez par exemple un wash-in en avançant « Post : début ». Le temps suit le numéro réel des sweeps.',
                          'The selected baseline and post sweeps are the ones analyzed and inspected; exclude e.g. a wash-in by moving “Post: start”. Time follows the actual sweep numbers.'))

    if bsl_s > bsl_e or pst_s > pst_e or cnqx_s > cnqx_e:
        st.error(tr('La sélection des sweeps est inversée.', 'The sweep selection is reversed.')); st.stop()
    sigs_cnqx = []
    for s in range(cnqx_s, cnqx_e + 1):
        abf_p.setSweep(s); sigs_cnqx.append(abf_p.sweepY)
    trace_cnqx_ref = np.mean(sigs_cnqx, axis=0)

    st.sidebar.header(T['zoom'])
    x_range = st.sidebar.slider(T['zoom_x'], 0.0, abf_b.sweepLengthSec, (min(0.05, abf_b.sweepLengthSec / 3), min(0.15, abf_b.sweepLengthSec)))
    _ref = trace_cnqx_ref - np.median(trace_cnqx_ref)
    _span = []
    for _i in range(bsl_s, bsl_e + 1):
        abf_b.setSweep(_i); _span.append(abf_b.sweepY - np.median(abf_b.sweepY))
    _span = np.mean(_span, axis=0) - _ref[:len(_span[0])] if len(_span) else _ref
    y_lim = float(np.ceil(max(0.5, 1.2 * np.nanmax(np.abs(_span))) * 2) / 2)
    y_range = st.sidebar.slider(T['zoom_y'], -y_lim, y_lim, (-y_lim, y_lim / 4))

    st.sidebar.header(T['measure'])
    t_bsl_start = st.sidebar.number_input(T['zero_s'], value=0.030, format="%.3f")
    t_bsl_end = st.sidebar.number_input(T['zero_e'], value=0.100, format="%.3f")
    p_start = st.sidebar.number_input(T['peak_s'], value=0.108, format="%.3f")
    p_end = st.sidebar.number_input(T['peak_e'], value=0.140, format="%.3f")
    _pol_options = [tr("Négatif (vers le bas)", "Negative (downward)"), tr("Positif (vers le haut)", "Positive (upward)")]
    negative = st.sidebar.radio(tr("Polarité du fEPSP", "fEPSP polarity"), _pol_options) == _pol_options[0]
    st.sidebar.caption(tr("Pente : régression dans la fenêtre 20–80 % repérée sur la réponse moyenne de baseline, en mV/ms (valeur absolue).",
                          "Slope: regression in the 20–80% window located on the mean baseline response, in mV/ms (absolute value)."))
    use_fv = st.sidebar.checkbox(tr("Mesurer la volée de fibres", "Measure the fibre volley"), value=False,
                                 help=tr("Mesurée sur la trace brute (la soustraction CNQX la supprime). Sert à vérifier que la stimulation reste stable.",
                                         "Measured on the raw trace (the CNQX subtraction removes it). Used to check that stimulation stays stable."))
    fv_win = None
    if use_fv:
        c_fv1, c_fv2 = st.sidebar.columns(2)
        fv_win = (c_fv1.number_input(tr("Volée : début", "Volley: start"), value=0.101, format="%.4f"),
                  c_fv2.number_input(tr("Volée : fin", "Volley: end"), value=0.1035, format="%.4f"))
        if fv_win[0] >= fv_win[1]:
            st.error(tr("Fenêtre de la volée inversée.", "Fibre-volley window is reversed.")); st.stop()
    if norm_start >= norm_end or t_bsl_start >= t_bsl_end or p_start >= p_end:
        st.error(tr("Vérifiez les fenêtres : chaque début doit précéder sa fin.", "Check the windows: each start must precede its end."))
        st.stop()

    if t_bsl_start < 0 or p_start < 0 or max(t_bsl_end,p_end) > abf_b.sweepX[-1]:
        st.error(tr('Les fenêtres de mesure doivent rester dans la durée du sweep.', 'Measurement windows must lie within the sweep.')); st.stop()
    if pst_e >= cnqx_s:
        st.error(tr('Les sweeps post analysés doivent précéder la référence CNQX : « Post : fin » doit être inférieur au 1er sweep CNQX.',
                    'Analyzed post sweeps must precede the CNQX reference: “Post: end” must be below the first CNQX sweep.')); st.stop()
    extraction_signature = (identity_b, identity_p, bsl_s, bsl_e, pst_s, pst_e, cnqx_s, cnqx_e, t_bsl_start, t_bsl_end, p_start, p_end, negative, fv_win)
    if st.session_state.get('ltp_extraction_signature') != extraction_signature:
        st.session_state.extracted_data = None
        st.session_state.ltp_extraction_signature = extraction_signature

    # --- FONCTIONS MATHÉMATIQUES ---
    def get_avg(abf, idxs, cnqx, f_bsl):
        sigs = []
        for i in idxs:
            abf.setSweep(i)
            min_l = min(len(abf.sweepY), len(cnqx))
            s = abf.sweepY[:min_l] - cnqx[:min_l]
            sigs.append(s - np.mean(s[(abf.sweepX[:min_l] >= f_bsl[0]) & (abf.sweepX[:min_l] <= f_bsl[1])]))
        return abf.sweepX[:min_l], np.mean(sigs, axis=0)

    # --- AFFICHAGE DES ONGLETS ---
    tab1, tab2, tab3, tab4 = st.tabs(T['tabs'])

    with tab1:
        st.subheader(T['inspect_sub'])
        t_b, s_b = get_avg(abf_b, range(bsl_s, bsl_e+1), trace_cnqx_ref, (t_bsl_start, t_bsl_end))
        t_p, s_p = get_avg(abf_p, range(pst_s, pst_e+1), trace_cnqx_ref, (t_bsl_start, t_bsl_end))
        
        fig, ax = plt.subplots(figsize=(12, 4))
        mask_cnqx_zero = (abf_p.sweepX >= t_bsl_start) & (abf_p.sweepX <= t_bsl_end)
        cnqx_centered = trace_cnqx_ref - np.mean(trace_cnqx_ref[mask_cnqx_zero])
        ax.plot(abf_p.sweepX, cnqx_centered, label=T['trace_cnqx'], color="gray", ls="--", alpha=0.4)
        ax.plot(t_b, s_b, label=T['trace_bsl'], color="#1f77b4", lw=2)
        ax.plot(t_p, s_p, label=T['trace_post'], color="#d62728", alpha=0.8, lw=2)
        ax.axvspan(t_bsl_start, t_bsl_end, color='gray', alpha=0.1, label=T['zone_zero'])
        ax.axvspan(p_start, p_end, color='purple', alpha=0.1, label=T['zone_peak'])
        ax.set_xlim(x_range[0], x_range[1]); ax.set_ylim(y_range[0], y_range[1])
        ax.axhline(0, color='black', lw=1); ax.legend(); show_figure(fig, key="plasticity_1")

    if st.button(T['btn_extract'], width="stretch"):
        def sweeps(abf):
            out = []
            for i in abf.sweepList:
                abf.setSweep(i); out.append(np.array(abf.sweepY, dtype=float))
            return out
        course, _ = analyze_fepsp_pair(abf_b.sweepX, sweeps(abf_b), sweeps(abf_p), range(cnqx_s, cnqx_e + 1),
                                       zero_win=(t_bsl_start, t_bsl_end), peak_win=(p_start, p_end), negative=negative,
                                       fv_win=fv_win, sweep_interval_s=1.0, induction_min=0.0,
                                       base_idx=range(bsl_s, bsl_e + 1), post_idx=range(pst_s, pst_e + 1))
        st.session_state.extracted_data = course

    if st.session_state.extracted_data is not None:
        course = st.session_state.extracted_data.copy()
        dt_m = delta_t / 60.0
        # baseline: 0 = last selected baseline sweep; post: actual sweep number, so skipped sweeps keep their time
        course['Time_min'] = np.where(course.Phase == 'baseline', (course.Sweep - bsl_e) * dt_m,
                                      duree_induction + (course.Sweep + 1) * dt_m)
        measures = ['Amp', 'Charge', 'Slope'] + (['FV'] if 'FV_raw' in course else [])
        usable, dropped = [], []
        for name in measures:
            try:
                normalize_columns(course, (norm_start, norm_end), [name]); usable.append(name)
            except ValueError:
                dropped.append(name)
        if 'Amp' not in usable or 'Charge' not in usable:
            st.error(tr("La fenêtre de normalisation ne contient pas de référence exploitable (amplitude/charge nulle ou absente). Ajustez la période de référence ou la polarité.",
                        "The normalization window holds no usable reference (zero or missing amplitude/charge). Adjust the reference period or the polarity."))
            st.stop()
        if dropped:
            st.warning(tr(f"Mesure(s) non normalisable(s) sur la référence, ignorée(s) : {', '.join(dropped)}. Vérifiez la fenêtre du pic (la pente exige une phase montante visible).",
                          f"Measure(s) without a usable reference, skipped: {', '.join(dropped)}. Check the peak window (the slope needs a visible rising phase)."))
        df, refs = normalize_columns(course, (norm_start, norm_end), usable)
        df_bin = bin_columns(df, bin_min, usable).rename(columns={'Charge_m': 'Ch_m', 'Charge_sem': 'Ch_sem', 'Charge_sd': 'Ch_sd'}).set_index('Bin_id')
        tm_b, tm_p = df.Time_min[df.Phase == 'baseline'], df.Time_min[df.Phase == 'post']
        data = {'amp_b': df.Amp_raw[df.Phase == 'baseline'], 'amp_p': df.Amp_raw[df.Phase == 'post'],
                'area_b': df.Charge_raw[df.Phase == 'baseline'], 'area_p': df.Charge_raw[df.Phase == 'post']}
        _ref = df[df.Time_min.between(norm_start, norm_end)]
        _cv = {name: 100 * _ref[f'{name}_raw'].std() / _ref[f'{name}_raw'].mean() for name in usable}
        st.caption(tr("Variabilité de la baseline (CV entre sweeps de la référence) : ", "Baseline variability (CV across reference sweeps): ")
                   + ", ".join(f"{name} {v:.0f} %" for name, v in _cv.items()))
        _noisy = [name for name, v in _cv.items() if v > 30]
        if _noisy:
            st.warning(tr(f"Mesure(s) très variable(s) en baseline (CV > 30 %) : {', '.join(_noisy)}. Préférez une mesure plus stable pour conclure.",
                          f"Highly variable measure(s) at baseline (CV > 30%): {', '.join(_noisy)}. Prefer a more stable measure to conclude."))
        _sw = course.attrs.get('slope_window_s')
        if _sw:
            st.caption(tr(f"Fenêtre de pente (20–80 % de la réponse moyenne de baseline) : {_sw[0]*1000:.1f}–{_sw[1]*1000:.1f} ms, appliquée à chaque sweep.",
                          f"Slope window (20–80% of the mean baseline response): {_sw[0]*1000:.1f}–{_sw[1]*1000:.1f} ms, applied to every sweep."))
        n_slope_nan = int(df.Slope_raw.isna().sum())
        if n_slope_nan:
            st.caption(tr(f"Pente non mesurable sur {n_slope_nan} sweep(s) (pas de phase montante franche) ; ils sont ignorés pour la pente.",
                          f"Slope not measurable on {n_slope_nan} sweep(s) (no clear rising phase); they are skipped for the slope."))
        st.caption(tr('Les barres décrivent la dispersion des sweeps dans cet enregistrement. Les comparaisons entre animaux/cellules sont réalisées dans la page Statistiques.',
                      'Bars describe sweep dispersion within this recording. Comparisons between animals/cells belong on the Statistics page.'))

        with tab2:
            st.subheader(T['raw_sub'])
            extra = [m for m in ('Slope', 'FV') if m in usable]
            fig_r, axes_r = plt.subplots(2 + len(extra), 1, figsize=(12, 4.5 * (2 + len(extra))), sharex=True)
            ax_r1, ax_r2 = axes_r[0], axes_r[1]
            for ax_x, name in zip(axes_r[2:], extra):
                ax_x.scatter(tm_b, df[f'{name}_raw'][df.Phase == 'baseline'], color='#9467bd', s=15, alpha=0.5)
                ax_x.scatter(tm_p, df[f'{name}_raw'][df.Phase == 'post'], color='black', s=15, alpha=0.5)
                ax_x.axvspan(0, duree_induction, color='gray', alpha=0.1)
                ax_x.set_ylabel(tr('Pente 20–80 % (mV/ms)', '20–80% slope (mV/ms)') if name == 'Slope' else tr('Volée de fibres (mV)', 'Fibre volley (mV)'))
            ax_r1.scatter(tm_b, data['amp_b'], color='#1f77b4', s=15, alpha=0.5, label=T['trace_bsl'])
            ax_r1.scatter(tm_p, data['amp_p'], color='black', s=15, alpha=0.5, label="Post")
            ax_r1.axvspan(0, duree_induction, color='gray', alpha=0.1, label=T['induction'])
            ax_r1.set_ylabel(T['amp_raw']); ax_r1.legend()
            ax_r2.scatter(tm_b, data['area_b'], color='#2ca02c', s=15, alpha=0.5)
            ax_r2.scatter(tm_p, data['area_p'], color='black', s=15, alpha=0.5)
            ax_r2.axvspan(0, duree_induction, color='gray', alpha=0.1)
            ax_r2.set_ylabel(T['charge_raw']); axes_r[-1].set_xlabel(T['time_min'])
            show_figure(fig_r, key="plasticity_2")

        with tab3:
            st.subheader(f"{T['norm_sub']} ({T['mean_label']} ± {error_type})")
            err_amp = df_bin['Amp_sem'] if error_type.startswith('SEM') else df_bin['Amp_sd']
            err_ch = df_bin['Ch_sem'] if error_type.startswith('SEM') else df_bin['Ch_sd']
            has_slope = 'Slope' in usable
            fig_n, axes_n = plt.subplots(2 + has_slope, 1, figsize=(12, 5 * (2 + has_slope)), sharex=True)
            if has_slope:
                ax_s = axes_n[2]
                err_s = df_bin['Slope_sem'] if error_type.startswith('SEM') else df_bin['Slope_sd']
                ax_s.scatter(df['Time_min'], df['Slope_norm'], color='#d8c6ea', s=8, alpha=0.4)
                ax_s.errorbar(df_bin['Time_avg'], df_bin['Slope_m'], yerr=err_s, fmt='D', color='#5b2a86', capsize=3)
                ax_s.axvspan(norm_start, norm_end, color='#1f77b4', alpha=0.1)
                ax_s.axvspan(0, duree_induction, color='gray', alpha=0.15)
                ax_s.axhline(100, color='red', ls='--', lw=1)
                ax_s.set_ylabel(tr('Pente 20–80 % (% baseline)', '20–80% slope (% baseline)'))
            ax_n2, ax_n1 = axes_n[0], axes_n[1]  # charge (main measure) on top, then amplitude, then slope
            ax_n1.scatter(df['Time_min'], df['Amp_norm'], color='lightgray', s=8, alpha=0.3)
            ax_n1.errorbar(df_bin['Time_avg'], df_bin['Amp_m'], yerr=err_amp, fmt='o', color='black', capsize=3)
            ax_n1.axvspan(norm_start, norm_end, color='#1f77b4', alpha=0.1)
            ax_n1.axvspan(0, duree_induction, color='gray', alpha=0.15)
            ax_n1.axhline(100, color='red', ls='--', lw=1)
            ax_n1.set_ylabel(T['amp_pct'])
            ax_n2.scatter(df['Time_min'], df['Charge_norm'], color='lightblue', s=8, alpha=0.3)
            ax_n2.errorbar(df_bin['Time_avg'], df_bin['Ch_m'], yerr=err_ch, fmt='s', color='blue', capsize=3, label=f"{T['mean_label']} ({error_type})")
            ax_n2.axvspan(norm_start, norm_end, color='#1f77b4', alpha=0.1, label=T['norm_period_label'])
            ax_n2.axvspan(0, duree_induction, color='gray', alpha=0.15, label=T['induction'])
            ax_n2.axhline(100, color='red', ls='--', lw=1)
            ax_n2.set_ylabel(T['charge_pct']); ax_n2.legend(); axes_n[-1].set_xlabel(T['time_min'])
            show_figure(fig_n, key="plasticity_3")
            
            st.markdown(f"### {T['export_header']}")
            nom_export = st.text_input(T['export_name'], value=f"{final_portee_id}_{f_base.name.split('.')[0]}.csv")
            if not nom_export.endswith(".csv"): nom_export += ".csv"
            df_export = df_bin.copy().reset_index()
            df_export.insert(0, 'Portee', final_portee_id)
            df_export.insert(1, 'Source', f_base.name)
            for name, value in metadata.items(): df_export[name] = value
            export_parameters(dict(metadata=metadata, baseline_sha256=identity_b, post_sha256=identity_p, extraction=extraction_signature, slope_range=[0.2, 0.8], negative_polarity=negative, fibre_volley_window_s=fv_win, normalization=[norm_start,norm_end], sweep_interval_s=delta_t, induction_min=duree_induction, bin_min=bin_min), key='plasticity')
            st.download_button(T['export_btn'], df_export.to_csv(index=False), nom_export)
            sweep_export = df.assign(**metadata)
            st.download_button(tr('CSV : mesures brutes et normalisées par sweep', 'CSV: raw and normalized measures per sweep'), sweep_export.to_csv(index=False), nom_export.removesuffix('.csv') + '_Sweeps.csv')

        with tab4:
            st.markdown(T['readme_content'])


