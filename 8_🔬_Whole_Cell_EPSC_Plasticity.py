"""Whole-cell evoked EPSC plasticity (LTP/LTD) in voltage clamp — no CNQX subtraction."""
import json
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
import streamlit as st
from ephys_analysis import read_abf
from ephys_io import digest, bundle
from ephys_plasticity import (detect_test_pulse, measure_sweep, build_time_course,
                              normalize_and_flag, bin_time_course, cell_summary)
from ephys_tutorials import render_beginner_guide
from ephys_ui import recording_metadata, session_compute, show_figure

lang = st.session_state.get("global_language", "Français")
en = lang == "English"
def tr(fr, english):
    return english if en else fr

render_beginner_guide("wc_ltp", lang)
st.title(tr("🔬 Plasticité des EPSC en cellule entière", "🔬 Whole-cell EPSC plasticity"))
st.caption(tr(
    "EPSC évoqués en voltage-clamp, avant et après induction (LTP/LTD). Amplitude, charge, rapport de paires de pulses, "
    "résistance d’accès, résistance membranaire et courant de maintien sont mesurés sweep par sweep. Pas de soustraction CNQX.",
    "Evoked EPSCs in voltage clamp, before and after induction (LTP/LTD). Amplitude, charge, paired-pulse ratio, access "
    "resistance, membrane resistance and holding current are measured sweep by sweep. No CNQX subtraction.",
))

# --- 1. Files ---------------------------------------------------------------------------
st.sidebar.header(tr("📂 1. Fichiers", "📂 1. Files"))
f_base = st.sidebar.file_uploader(tr("Baseline (.abf)", "Baseline (.abf)"), type=["abf"], key="wc_base")
f_post = st.sidebar.file_uploader(tr("Post-induction (.abf)", "Post-induction (.abf)"), type=["abf"], key="wc_post")
if not (f_base and f_post):
    st.info(tr("Chargez l’enregistrement baseline et l’enregistrement post-induction (voltage-clamp, courant en pA).",
               "Upload the baseline and post-induction recordings (voltage clamp, current in pA)."))
    st.stop()

metadata = recording_metadata("wc_ltp", f_base.name)
payload_b, payload_p = f_base.getvalue(), f_post.getvalue()
id_b, id_p = digest(payload_b), digest(payload_p)
try:
    abf_b = session_compute("wc_abf_base", id_b, lambda: read_abf(payload_b))
    abf_p = session_compute("wc_abf_post", id_p, lambda: read_abf(payload_p))
except Exception as exc:
    st.error(tr(f"Lecture ABF impossible : {exc}", f"Could not read ABF: {exc}"))
    st.stop()

channel = 0
if max(abf_b.channelCount, abf_p.channelCount) > 1:
    channel = st.sidebar.number_input(tr("Canal d’enregistrement", "Recording channel"), 0,
                                      min(abf_b.channelCount, abf_p.channelCount)-1, 0)
for abf, label in ((abf_b, "baseline"), (abf_p, "post")):
    abf.setSweep(0, channel=channel)
    if abf.sweepUnitsY not in ("pA", "nA"):
        st.error(tr(f"Fichier {label} : courant attendu en pA ou nA (unité lue : {abf.sweepUnitsY}). Cette page analyse le voltage-clamp.",
                    f"{label} file: current expected in pA or nA (read: {abf.sweepUnitsY}). This page analyzes voltage clamp."))
        st.stop()


def sweep_arrays(abf, sweep):
    abf.setSweep(sweep, channel=channel)
    scale = 1000.0 if abf.sweepUnitsY == "nA" else 1.0
    command = np.asarray(abf.sweepC, float) if abf.sweepUnitsC == "mV" else None
    return np.asarray(abf.sweepX, float), np.asarray(abf.sweepY, float) * scale, command


# --- 2. Protocol ------------------------------------------------------------------------
st.sidebar.header(tr("⏳ 2. Protocole", "⏳ 2. Protocol"))
default_interval = float(getattr(abf_b, "sweepIntervalSec", 0) or 0) or 10.0
sweep_interval = st.sidebar.number_input(tr("Intervalle entre sweeps (s)", "Sweep interval (s)"), min_value=0.1, value=default_interval)
induction_min = st.sidebar.number_input(tr("Durée de l’induction (min)", "Induction duration (min)"), min_value=0.0, value=5.0)
c1, c2 = st.sidebar.columns(2)
b_first = c1.number_input(tr("Baseline : 1er sweep", "Baseline: first sweep"), 0, abf_b.sweepCount-1, 0)
b_last = c2.number_input(tr("Baseline : dernier", "Baseline: last"), 0, abf_b.sweepCount-1, abf_b.sweepCount-1)
c3, c4 = st.sidebar.columns(2)
p_first = c3.number_input(tr("Post : 1er sweep", "Post: first sweep"), 0, abf_p.sweepCount-1, 0)
p_last = c4.number_input(tr("Post : dernier", "Post: last"), 0, abf_p.sweepCount-1, abf_p.sweepCount-1)
if b_first > b_last or p_first > p_last:
    st.error(tr("Sélection de sweeps inversée.", "Sweep selection is reversed."))
    st.stop()
dt_min = sweep_interval / 60
post_end_min = induction_min + (p_last - p_first + 1) * dt_min
c5, c6 = st.sidebar.columns(2)
norm_start = c5.number_input(tr("Référence 100 % : début (min)", "100% reference: start (min)"), value=float(-min(10.0, (b_last-b_first)*dt_min)))
norm_end = c6.number_input(tr("Référence : fin (min)", "Reference: end (min)"), value=0.0)
c7, c8 = st.sidebar.columns(2)
late_start = c7.number_input(tr("Fenêtre tardive : début (min)", "Late window: start (min)"), value=float(round(max(induction_min, post_end_min-10), 2)))
late_end = c8.number_input(tr("Fenêtre tardive : fin (min)", "Late window: end (min)"), value=float(round(post_end_min, 2)))
bin_min = st.sidebar.number_input(tr("Taille des bins (min)", "Bin size (min)"), min_value=0.1, value=1.0, step=0.5)
if norm_start >= norm_end or late_start >= late_end:
    st.error(tr("Chaque fenêtre doit commencer avant de finir.", "Each window must start before it ends."))
    st.stop()

# --- 3. Measurement ---------------------------------------------------------------------
st.sidebar.header(tr("📏 3. Mesures (s)", "📏 3. Measurements (s)"))
polarity = st.sidebar.radio(tr("Polarité de l’EPSC", "EPSC polarity"), [tr("Entrant (vers le bas)", "Inward (downward)"),
                                                                       tr("Sortant (vers le haut)", "Outward (upward)")])
inward = polarity.startswith(("Entrant", "Inward"))
length = float(abf_b.sweepLengthSec)
c9, c10 = st.sidebar.columns(2)
zero_win = (c9.number_input(tr("Zéro : début", "Zero: start"), value=min(.09, length/3), format="%.4f"),
            c10.number_input(tr("Zéro : fin", "Zero: end"), value=min(.099, length/3+.009), format="%.4f"))
c11, c12 = st.sidebar.columns(2)
peak_win = (c11.number_input(tr("Pic : début", "Peak: start"), value=min(.1, length/2), format="%.4f"),
            c12.number_input(tr("Pic : fin", "Peak: end"), value=min(.13, length/2+.03), format="%.4f"))
peak_avg_ms = st.sidebar.number_input(tr("Moyenne autour du pic (± ms)", "Average around the peak (± ms)"),
                                      min_value=0.0, value=0.2, step=0.1,
                                      help=tr("0 = valeur du seul point extrême.", "0 = single extreme sample."))
use_ppr = st.sidebar.checkbox(tr("Paires de pulses (PPR)", "Paired pulses (PPR)"), value=False)
ppr_win = None
if use_ppr:
    c13, c14 = st.sidebar.columns(2)
    ppr_win = (c13.number_input(tr("Pic 2 : début", "Peak 2: start"), value=min(.15, length*.6), format="%.4f"),
               c14.number_input(tr("Pic 2 : fin", "Peak 2: end"), value=min(.18, length*.6+.03), format="%.4f"))
    st.sidebar.caption(tr("PPR = amplitude 2 / amplitude 1, mesurées depuis la même ligne de base ; la décroissance du 1er EPSC n’est pas soustraite.",
                          "PPR = amplitude 2 / amplitude 1, both from the same baseline; the decay of the first EPSC is not subtracted."))

st.sidebar.subheader(tr("Test pulse et qualité", "Test pulse and quality"))
_, _, cmd0 = sweep_arrays(abf_b, b_first)
detected = detect_test_pulse(abf_b.sweepX, cmd0) if cmd0 is not None else None
use_tp = st.sidebar.checkbox(tr("Mesurer Rs, Rm et Ihold sur le test pulse", "Measure Rs, Rm and Ihold from the test pulse"),
                             value=detected is not None)
test_pulse = None
if use_tp:
    if detected:
        st.sidebar.caption(tr(f"Détecté dans la commande : {detected[0]*1000:.1f}–{detected[1]*1000:.1f} ms, {detected[2]:+.1f} mV.",
                              f"Detected in the command: {detected[0]*1000:.1f}–{detected[1]*1000:.1f} ms, {detected[2]:+.1f} mV."))
    c15, c16 = st.sidebar.columns(2)
    tp_start = c15.number_input(tr("Pulse : début", "Pulse: start"), value=float(detected[0]) if detected else .02, format="%.4f")
    tp_end = c16.number_input(tr("Pulse : fin", "Pulse: end"), value=float(detected[1]) if detected else .07, format="%.4f")
    tp_auto = cmd0 is not None and st.sidebar.checkbox(tr("Amplitude lue dans la commande", "Amplitude read from the command"), value=True)
    tp_dv = None if tp_auto else st.sidebar.number_input(tr("Amplitude du pulse (mV)", "Pulse amplitude (mV)"), value=-5.0)
    test_pulse = (tp_start, tp_end, tp_dv)
rs_tol = st.sidebar.number_input(tr("Tolérance de variation de Rs (%)", "Rs change tolerance (%)"), min_value=1.0, value=20.0)
exclude_flagged = st.sidebar.checkbox(tr("Exclure les sweeps hors tolérance", "Exclude out-of-tolerance sweeps"), value=False,
                                      help=tr("Sinon, ils sont seulement signalés.", "Otherwise they are only flagged."))
for a, b, name in [zero_win+(tr("zéro", "zero"),), peak_win+(tr("pic", "peak"),)] + ([ppr_win+("PPR",)] if ppr_win else []) + \
                  ([test_pulse[:2]+("test pulse",)] if test_pulse else []):
    if not 0 <= a < b <= length:
        st.error(tr(f"Fenêtre {name} invalide ou hors du sweep (0–{length:.3f} s).", f"Invalid {name} window or outside the sweep (0–{length:.3f} s)."))
        st.stop()

# --- Measurements -----------------------------------------------------------------------
settings = dict(baseline_sha256=id_b, post_sha256=id_p, channel=int(channel), sweep_interval_s=sweep_interval,
                induction_min=induction_min, baseline_sweeps=[int(b_first), int(b_last)], post_sweeps=[int(p_first), int(p_last)],
                normalization_min=[norm_start, norm_end], late_window_min=[late_start, late_end], bin_min=bin_min,
                inward=inward, zero_window_s=list(zero_win), peak_window_s=list(peak_win), peak_average_ms=peak_avg_ms,
                ppr_window_s=list(ppr_win) if ppr_win else None, test_pulse=list(test_pulse) if test_pulse else None,
                rs_tolerance_pct=rs_tol, exclude_flagged=exclude_flagged)
signature = json.dumps(settings, default=str)


def compute():
    def rows(abf, first, last):
        out = []
        for sweep in range(first, last+1):
            t, i, c = sweep_arrays(abf, sweep)
            r = measure_sweep(t, i, c, zero_win=zero_win, peak_win=peak_win, inward=inward, peak_avg_ms=peak_avg_ms,
                              ppr_win=ppr_win, test_pulse=test_pulse)
            out.append(dict(Sweep=sweep, **r))
        return out
    course = build_time_course(rows(abf_b, b_first, b_last), rows(abf_p, p_first, p_last), sweep_interval, induction_min)
    course, refs = normalize_and_flag(course, (norm_start, norm_end), rs_tolerance_pct=rs_tol, exclude_flagged=exclude_flagged)
    return course, refs

try:
    course, refs = session_compute("wc_course", signature, compute)
except ValueError as exc:
    st.error(tr(f"Mesure impossible : {exc}", f"Measurement failed: {exc}"))
    st.stop()
bins = bin_time_course(course, bin_min)
summary = dict(metadata, **cell_summary(course, (norm_start, norm_end), (late_start, late_end), refs, rs_tolerance_pct=rs_tol))
course_export = course.assign(**metadata)
summary_df = pd.DataFrame([summary])

# --- Display ----------------------------------------------------------------------------
m1, m2, m3, m4 = st.columns(4)
m1.metric(tr("EPSC baseline", "Baseline EPSC"), f"{refs['ref_amp_pA']:.1f} pA")
m2.metric(tr("Amplitude tardive", "Late amplitude"), f"{summary['Late_Amp_pct']:.0f} %" if np.isfinite(summary['Late_Amp_pct']) else "N/A")
if "Baseline_Rs_MOhm" in summary:
    m3.metric("Rs baseline", f"{summary['Baseline_Rs_MOhm']:.1f} MΩ")
    change = summary.get("Rs_change_late_pct", np.nan)
    m4.metric(tr("Variation de Rs (tardive)", "Rs change (late)"), f"{change:+.0f} %" if np.isfinite(change) else "N/A")
    if summary.get("Rs_stable") is False:
        st.warning(tr(f"Rs varie de plus de {rs_tol:.0f} % entre la baseline et la fenêtre tardive : interprétation de la plasticité à prendre avec prudence.",
                      f"Rs changes by more than {rs_tol:.0f}% between baseline and the late window: interpret plasticity with caution."))
if course.Rs_flag.any():
    st.caption(tr(f"{int(course.Rs_flag.sum())} sweeps hors tolérance Rs ({'exclus' if exclude_flagged else 'signalés, non exclus'}).",
                  f"{int(course.Rs_flag.sum())} sweeps outside the Rs tolerance ({'excluded' if exclude_flagged else 'flagged, not excluded'})."))

tabs = st.tabs([tr("📌 Inspection", "📌 Inspection"), tr("📉 Dynamique brute", "📉 Raw dynamics"),
                tr("📈 Normalisé", "📈 Normalized"), tr("💾 Export", "💾 Export"), tr("📖 Méthodes", "📖 Methods")])
figures = {}

with tabs[0]:
    def mean_trace(abf, sweeps):
        traces = [sweep_arrays(abf, s)[1] for s in sweeps]
        t = sweep_arrays(abf, sweeps[0])[0]
        n = min(len(x) for x in traces)
        avg = np.mean([x[:n] for x in traces], axis=0)
        zero = (t[:n] >= zero_win[0]) & (t[:n] <= zero_win[1])
        return t[:n], avg - avg[zero].mean()
    ref_sweeps = course.loc[course.Phase.eq("baseline") & course.Time_min.between(norm_start, norm_end) & course.Included, "Sweep"].tolist() or [b_last]
    late_sweeps = course.loc[course.Phase.eq("post") & course.Time_min.between(late_start, late_end) & course.Included, "Sweep"].tolist() or [p_last]
    t_b, y_b = mean_trace(abf_b, ref_sweeps)
    t_p, y_p = mean_trace(abf_p, late_sweeps)
    x_zoom = st.slider(tr("Zoom temporel (s)", "Time zoom (s)"), 0.0, length, (0.0, length))
    fig, ax = plt.subplots(figsize=(12, 4))
    ax.plot(t_b, y_b, color="#1f77b4", lw=1.5, label=tr("Moyenne référence", "Reference mean"))
    ax.plot(t_p, y_p, color="#d62728", lw=1.5, alpha=.85, label=tr("Moyenne fenêtre tardive", "Late-window mean"))
    ax.axvspan(*zero_win, color="gray", alpha=.15, label=tr("Zéro", "Zero"))
    ax.axvspan(*peak_win, color="purple", alpha=.12, label=tr("Pic", "Peak"))
    if ppr_win: ax.axvspan(*ppr_win, color="orange", alpha=.12, label=tr("Pic 2", "Peak 2"))
    if test_pulse: ax.axvspan(*test_pulse[:2], color="green", alpha=.08, label="Test pulse")
    ax.axhline(0, color="black", lw=.8)
    ax.set(xlim=x_zoom, xlabel=tr("Temps (s)", "Time (s)"), ylabel="pA")
    ax.legend(loc="best", fontsize=8)
    show_figure(fig, key="wc_ltp_traces")
    st.caption(tr("Traces moyennes, alignées sur la fenêtre zéro. Vérifiez que la fenêtre du pic contient l’EPSC entier et exclut l’artefact de stimulation.",
                  "Mean traces aligned on the zero window. Check that the peak window contains the whole EPSC and excludes the stimulus artifact."))

with tabs[1]:
    panels = [("Amp_raw", tr("Amplitude (pA)", "Amplitude (pA)"))]
    if ppr_win: panels.append(("PPR", "PPR"))
    if test_pulse: panels += [("Rs_MOhm", "Rs (MΩ)"), ("Rm_MOhm", "Rm (MΩ)")]
    panels.append(("Ihold_pA", "Ihold (pA)"))
    fig_r, axes = plt.subplots(len(panels), 1, figsize=(12, 2.6*len(panels)), sharex=True)
    axes = np.atleast_1d(axes)
    for ax, (column, label) in zip(axes, panels):
        ok = course.Included
        ax.scatter(course.Time_min[ok], course[column][ok], s=12, color="black", alpha=.6)
        if (~ok).any():
            ax.scatter(course.Time_min[~ok], course[column][~ok], s=12, color="red", marker="x", label=tr("exclu", "excluded"))
        if column == "Rs_MOhm" and "Rs_flag" in course and course.Rs_flag.any():
            flagged = course.Rs_flag & ok
            ax.scatter(course.Time_min[flagged], course[column][flagged], s=20, facecolors="none", edgecolors="red", label=tr("hors tolérance", "out of tolerance"))
        ax.axvspan(0, induction_min, color="gray", alpha=.12)
        ax.set_ylabel(label)
        if ax.get_legend_handles_labels()[0]: ax.legend(fontsize=8)
    axes[-1].set_xlabel(tr("Temps (min, 0 = début de l’induction)", "Time (min, 0 = induction onset)"))
    fig_r.tight_layout()
    show_figure(fig_r, key="wc_ltp_raw")
    figures["raw_dynamics"] = fig_r

with tabs[2]:
    err = st.radio(tr("Barres d’erreur (dispersion des sweeps de la cellule)", "Error bars (sweep dispersion within the cell)"), ["SEM", "SD"], horizontal=True)
    fig_n, (ax1, ax2) = plt.subplots(2, 1, figsize=(12, 8), sharex=True)
    for ax, raw, mean, spread, label, color in ((ax1, "Amp_norm", "Amp_m", "Amp_", tr("Amplitude (% baseline)", "Amplitude (% baseline)"), "black"),
                                                (ax2, "Charge_norm", "Ch_m", "Ch_", tr("Charge (% baseline)", "Charge (% baseline)"), "#1f4e9c")):
        ok = course.Included
        ax.scatter(course.Time_min[ok], course[raw][ok], s=8, color="lightgray")
        ax.errorbar(bins.Time_avg, bins[mean], yerr=bins[spread + err.lower()], fmt="o", color=color, capsize=3)
        ax.axvspan(norm_start, norm_end, color="#1f77b4", alpha=.1)
        ax.axvspan(late_start, late_end, color="#d62728", alpha=.08)
        ax.axvspan(0, induction_min, color="gray", alpha=.15)
        ax.axhline(100, color="red", ls="--", lw=1)
        ax.set_ylabel(label)
    ax2.set_xlabel(tr("Temps (min, 0 = début de l’induction)", "Time (min, 0 = induction onset)"))
    fig_n.tight_layout()
    show_figure(fig_n, key="wc_ltp_norm")
    figures["normalized"] = fig_n
    st.caption(tr("Bleu : référence 100 %. Rouge : fenêtre tardive résumée dans l’export. Les barres décrivent les sweeps d’une seule cellule ; "
                  "les comparaisons entre groupes se font dans la page Statistiques, avec une ligne par cellule.",
                  "Blue: 100% reference. Red: late window summarized in the export. Bars describe sweeps of one cell; "
                  "group comparisons belong on the Statistics page, with one row per cell."))

with tabs[3]:
    st.dataframe(summary_df, use_container_width=True)
    stem = st.text_input(tr("Nom de base des fichiers", "File name stem"), value=f"{metadata['Cell_ID']}_WC_LTP")
    st.download_button(tr("Résumé de la cellule (CSV, pour la page Statistiques)", "Cell summary (CSV, for the Statistics page)"),
                       summary_df.to_csv(index=False), f"{stem}_Summary.csv")
    st.download_button(tr("Mesures par sweep (CSV)", "Per-sweep measurements (CSV)"), course_export.to_csv(index=False), f"{stem}_Sweeps.csv")
    st.download_button(tr("Bins normalisés (CSV)", "Normalized bins (CSV)"), bins.assign(**metadata).to_csv(index=False), f"{stem}_Bins.csv")
    archive = session_compute("wc_archive", signature + json.dumps(metadata) + stem,
                              lambda: bundle({f"{stem}_Summary": summary_df, f"{stem}_Sweeps": course_export,
                                              f"{stem}_Bins": bins.assign(**metadata)}, figures, dict(settings, metadata=metadata)))
    st.download_button(tr("Dossier complet : CSV, figures et paramètres (ZIP)", "Full package: CSV, figures and settings (ZIP)"),
                       archive, f"{stem}.zip", mime="application/zip")

with tabs[4]:
    st.markdown(tr("""
**Amplitude** : moyenne du courant dans la fenêtre zéro soustraite, puis extremum dans la fenêtre du pic (vers le bas pour un EPSC entrant), moyenné sur ± la durée choisie. Valeur positive, en pA.

**Charge** : intégrale du courant (référencé au zéro, polarité corrigée) sur toute la fenêtre du pic, en pC.

**PPR** : amplitude du 2e EPSC / amplitude du 1er, depuis la même ligne de base. La queue du 1er EPSC n’est pas soustraite ; avec un intervalle court, le PPR est légèrement surestimé.

**Test pulse** : courant de maintien (Ihold) = moyenne des 5 ms précédant l’échelon. Rs = ΔV / ΔI au pic du transitoire capacitif (2 premières ms). Rt = ΔV / ΔI stationnaire (30 % finaux de l’échelon). Rm = Rt − Rs. Avec un filtre analogique ou une fréquence d’échantillonnage basse, le pic du transitoire est atténué et Rs surestimée : comparer Rs au sein d’une cellule, pas entre montages.

**Contrôle de qualité** : la référence de Rs est sa moyenne sur la fenêtre de normalisation. Un sweep dont Rs s’écarte de plus de la tolérance (20 % par défaut) est signalé et peut être exclu. Le résumé indique aussi si Rs reste stable entre la baseline et la fenêtre tardive (`Rs_stable`).

**Temps** : 0 = début de l’induction. Les sweeps baseline sont placés avant 0, les sweeps post-induction après la durée d’induction, à l’intervalle indiqué.

**Statistiques** : le résumé de chaque cellule (`Late_Amp_pct`, `Late_PPR`…) se charge directement dans la page Statistiques, avec Animal_ID comme unité indépendante et Cell_ID comme sous-unité.
""", """
**Amplitude**: the mean current in the zero window is subtracted, then the extremum in the peak window (downward for an inward EPSC) is averaged over ± the chosen duration. Positive value, in pA.

**Charge**: integral of the current (zero-referenced, polarity-corrected) over the whole peak window, in pC.

**PPR**: amplitude of EPSC 2 / amplitude of EPSC 1, from the same baseline. The tail of EPSC 1 is not subtracted; at short intervals PPR is slightly overestimated.

**Test pulse**: holding current (Ihold) = mean of the 5 ms before the step. Rs = ΔV / ΔI at the peak of the capacitive transient (first 2 ms). Rt = ΔV / ΔI at steady state (last 30% of the step). Rm = Rt − Rs. Analog filtering or a low sampling rate attenuates the transient peak and overestimates Rs: compare Rs within a cell, not between rigs.

**Quality control**: the Rs reference is its mean over the normalization window. A sweep whose Rs departs by more than the tolerance (20% by default) is flagged and can be excluded. The summary also reports whether Rs remains stable between baseline and the late window (`Rs_stable`).

**Time**: 0 = induction onset. Baseline sweeps lie before 0; post-induction sweeps start after the induction duration, at the stated interval.

**Statistics**: each cell summary (`Late_Amp_pct`, `Late_PPR`…) loads directly into the Statistics page, with Animal_ID as the independent unit and Cell_ID as the nested unit.
"""))

for fig in figures.values():
    plt.close(fig)
