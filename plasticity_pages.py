"""Streamlit sections for plasticity: population time courses and batch analysis of recording pairs.

Called from the Averaged Curves and Batch pages; numerical work lives in ephys_plasticity.
"""
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
import streamlit as st
from ephys_analysis import read_abf
from ephys_io import read_table, digest, bundle
from ephys_plasticity import (analyze_fepsp_pair, normalize_columns, summarize_fepsp, population_time_course,
                              detect_test_pulse, measure_sweep, build_time_course, normalize_and_flag,
                              cell_summary, detect_cnqx_washin, induction_from_timestamps)
from ephys_ui import session_compute

MEASURE_LABELS = {
    'Slope': ('Pente 20–80 %', '20–80% slope'), 'Amp': ('Amplitude', 'Amplitude'),
    'Charge': ('Charge / aire', 'Charge / area'), 'FV': ('Volée de fibres', 'Fibre volley'),
}


# --- Population time courses --------------------------------------------------------------

def render_population(tr):
    st.title(tr("📈 Cinétiques de plasticité — population", "📈 Plasticity time courses — population"))
    files = st.file_uploader(
        tr("Exports `_Sweeps.csv` des pages de plasticité (fEPSP, cellule entière ou lots)",
           "`_Sweeps.csv` exports from the plasticity pages (fEPSP, whole cell or batch)"),
        type=["csv"], accept_multiple_files=True, key="pop_ltp_files")
    if not files:
        st.info(tr("Chargez un fichier par cellule, ou le fichier long produit par l’analyse par lots.",
                   "Upload one file per cell, or the long file produced by the batch analysis."))
        st.stop()
    frames, sources, seen = [], [], set()
    for f in files:
        fingerprint = digest(f.getvalue())
        if fingerprint in seen:
            st.error(tr(f"Fichier identique chargé plusieurs fois : {f.name}", f"Duplicate file uploaded: {f.name}"))
            st.stop()
        seen.add(fingerprint)
        try:
            d = read_table(f.getvalue())
        except ValueError as exc:
            st.error(str(exc)); st.stop()
        if "Time_min" not in d or not any(c.endswith("_norm") for c in d):
            st.error(tr(f"{f.name} : colonnes Time_min et *_norm attendues (export `_Sweeps.csv`).",
                        f"{f.name}: Time_min and *_norm columns expected (`_Sweeps.csv` export)."))
            st.stop()
        d["Source_File"] = f.name
        for column, fallback in (("Condition", tr("Groupe 1", "Group 1")), ("Animal_ID", ""),
                                 ("Cell_ID", f.name.removesuffix(".csv").removesuffix("_Sweeps"))):
            if column not in d:
                d[column] = fallback
            d[column] = d[column].fillna(fallback).astype(str)
        frames.append(d)
        sources.append(dict(name=f.name, sha256=fingerprint))
    data = pd.concat(frames, ignore_index=True)
    ids = data.groupby(["Source_File", "Cell_ID"], as_index=False)[["Condition", "Animal_ID"]].first()
    st.caption(tr("Vérifiez les identifiants : l’animal est l’unité indépendante par défaut.",
                  "Check identifiers: the animal is the default independent unit."))
    ids = st.data_editor(ids, disabled=["Source_File", "Cell_ID"], hide_index=True, key="pop_ltp_ids")
    data = data.drop(columns=["Condition", "Animal_ID"]).merge(ids, on=["Source_File", "Cell_ID"], validate="many_to_one")
    measures = [m for m in MEASURE_LABELS if f"{m}_norm" in data]
    c1, c2, c3 = st.columns(3)
    default = measures.index("Charge") if "Slope" in measures and "Charge" in measures else 0  # fEPSP files: charge first
    measure = c1.selectbox(tr("Mesure", "Measure"), measures, index=default,
                           format_func=lambda m: tr(*MEASURE_LABELS[m]))
    unit = c2.radio(tr("Unité indépendante", "Independent unit"), ["Animal_ID", "Cell_ID"], horizontal=True)
    bin_min = c3.number_input(tr("Bins (min)", "Bins (min)"), min_value=.1, value=2., step=.5)
    error_choice = st.radio(tr("Incertitude", "Uncertainty"), ["SEM", tr("IC à 95 % (Student)", "95% CI (Student)")], horizontal=True)
    individual = st.checkbox(tr("Afficher les unités individuelles", "Show individual units"), False)
    if unit == "Animal_ID" and ids.Animal_ID.replace(r"^\s*$", np.nan, regex=True).isna().any():
        st.error(tr("Renseignez Animal_ID pour chaque cellule, ou choisissez Cell_ID comme unité.",
                    "Fill in Animal_ID for every cell, or choose Cell_ID as the unit."))
        st.stop()
    for column in ["Time_min", f"{measure}_norm"]:
        data[column] = pd.to_numeric(data[column], errors="coerce")
    units, summary = population_time_course(data, measure, bin_min, unit)
    fig, ax = plt.subplots(figsize=(11, 4.8))
    colors = plt.get_cmap("tab10")
    for k, condition in enumerate(pd.unique(summary.Condition)):
        s = summary.loc[summary.Condition.eq(condition)].sort_values("Time_min")
        if individual:
            key = "Animal_ID" if unit == "Animal_ID" else "Unit"
            for _, u in units.loc[units.Condition.eq(condition)].groupby(key):
                ax.plot(u.Time_min, u[f"{measure}_norm"], color=colors(k % 10), alpha=.2, lw=.8)
        err = s.SEM if error_choice == "SEM" else s.CI95_halfwidth
        n_units = units.loc[units.Condition.eq(condition), "Animal_ID" if unit == "Animal_ID" else "Unit"].nunique()
        ax.errorbar(s.Time_min, s.Mean, yerr=err, fmt="o", ms=4, capsize=2, color=colors(k % 10),
                    label=f"{condition} (n = {n_units})")
    ax.axhline(100, color="gray", ls="--", lw=1)
    ax.set(xlabel=tr("Temps (min, 0 = début de l’induction)", "Time (min, 0 = induction onset)"),
           ylabel=tr(f"{MEASURE_LABELS[measure][0]} (% baseline)", f"{MEASURE_LABELS[measure][1]} (% baseline)"))
    ax.spines[["top", "right"]].set_visible(False)
    ax.legend(frameon=False)
    fig.tight_layout()
    st.pyplot(fig)
    st.caption(tr(
        f"Sweeps moyennés par cellule et par bin, puis cellules moyennées par animal ; une contribution par {unit}. "
        "Les barres décrivent l’incertitude de la moyenne à chaque bin ; pour comparer les conditions, résumez une fenêtre tardive "
        "(colonne Late_*_pct des résumés) dans la page Statistiques.",
        f"Sweeps averaged per cell and bin, then cells averaged per animal; one contribution per {unit}. "
        "Bars describe uncertainty of the mean at each bin; to compare conditions, summarize a late window "
        "(Late_*_pct column of the summaries) on the Statistics page."))
    st.dataframe(summary, width="stretch")
    settings = dict(measure=measure, unit=unit, bin_min=bin_min, error=error_choice, sources=sources,
                    identifiers=ids.to_dict("records"),
                    aggregation="sweeps within cell and bin, then equal cell means within animal")
    archive = session_compute("pop_ltp_archive", str(settings),
                              lambda: bundle({"units": units, "summary": summary}, {"plasticity_population": fig}, settings))
    st.download_button(tr("Télécharger figure (PDF/SVG/PNG) et tableaux", "Download figure (PDF/SVG/PNG) and tables"),
                       archive, "plasticity_population.zip", mime="application/zip")
    plt.close(fig)


# --- Batch analysis of baseline/post pairs ------------------------------------------------

def _sweeps(abf, channel=0):
    ys, cs = [], []
    for sweep in abf.sweepList:
        abf.setSweep(sweep, channel=channel)
        scale = 1000.0 if abf.sweepUnitsY == "nA" else 1.0
        ys.append(np.asarray(abf.sweepY, float) * scale)
        cs.append(np.asarray(abf.sweepC, float) if abf.sweepUnitsC == "mV" else None)
    abf.setSweep(0, channel=channel)
    return np.asarray(abf.sweepX, float), ys, cs


def _window_inputs(tr, label, key, start, end, container=st):
    a, b = container.columns(2)
    lo = a.number_input(tr(f"{label[0]} : début", f"{label[1]}: start"), value=start, format="%.4f", key=key + "_a")
    hi = b.number_input(tr(f"{label[0]} : fin", f"{label[1]}: end"), value=end, format="%.4f", key=key + "_b")
    if lo >= hi:
        st.error(tr(f"Fenêtre « {label[0]} » inversée.", f"“{label[1]}” window is reversed.")); st.stop()
    return (lo, hi)


def render_batch(kind, tr):
    is_wc = kind == "wc"
    c1, c2 = st.columns(2)
    base_files = c1.file_uploader(tr("Fichiers baseline (.abf)", "Baseline files (.abf)"), type=["abf"],
                                  accept_multiple_files=True, key=f"bp_{kind}_base")
    post_files = c2.file_uploader(tr("Fichiers post-induction (.abf)", "Post-induction files (.abf)"), type=["abf"],
                                  accept_multiple_files=True, key=f"bp_{kind}_post")
    if not (base_files and post_files):
        st.info(tr("Chargez les baselines et les enregistrements post-induction, puis associez-les dans le tableau.",
                   "Upload baselines and post-induction recordings, then pair them in the table."))
        st.stop()
    for group in (base_files, post_files):
        if len({f.name for f in group}) != len(group):
            st.error(tr("Les noms des fichiers doivent être distincts.", "File names must be unique.")); st.stop()
    base_by_name = {f.name: f for f in sorted(base_files, key=lambda f: f.name)}
    post_by_name = {f.name: f for f in sorted(post_files, key=lambda f: f.name)}
    post_names = list(post_by_name)
    st.caption(tr("Associations proposées par ordre alphabétique : corrigez la colonne Post si besoin.",
                  "Pairs proposed in alphabetical order: correct the Post column if needed."))
    pairs = st.data_editor(
        pd.DataFrame([dict(Baseline=name, Post=post_names[i] if i < len(post_names) else None,
                           Condition=tr("Groupe 1", "Group 1"), Animal_ID="", Cell_ID=name.removesuffix(".abf"))
                      for i, name in enumerate(base_by_name)]),
        column_config={"Post": st.column_config.SelectboxColumn(options=post_names, required=True)},
        disabled=["Baseline"], hide_index=True, key=f"bp_{kind}_pairs")
    if pairs.Post.isna().any():
        st.error(tr("Chaque baseline doit avoir un fichier post associé.", "Every baseline needs a post file.")); st.stop()

    st.subheader(tr("Réglages communs", "Shared settings"))
    p1, p2, p3 = st.columns(3)
    interval = p1.number_input(tr("Intervalle entre sweeps (s)", "Sweep interval (s)"), min_value=.1, value=10. if not is_wc else 10.)
    induction = p2.number_input(tr("Durée de l’induction (min)", "Induction duration (min)"), min_value=0., value=10. if not is_wc else 5.)
    params_auto_induction = st.checkbox(tr("Durée d’induction lue dans les heures des fichiers (sinon valeur ci-dessus)",
                                           "Induction duration read from the file times (otherwise the value above)"), True)
    bin_min = p3.number_input(tr("Bins (min)", "Bins (min)"), min_value=.1, value=1., step=.5)
    norm = _window_inputs(tr, ("Référence 100 % (min)", "100% reference (min)"), f"bp_{kind}_norm", -10., 0.)
    late = _window_inputs(tr, ("Fenêtre tardive (min)", "Late window (min)"), f"bp_{kind}_late", 30., 40.)
    negative = st.radio(tr("Polarité de la réponse", "Response polarity"),
                        [tr("Vers le bas (fEPSP négatif / EPSC entrant)", "Downward (negative fEPSP / inward EPSC)"),
                         tr("Vers le haut", "Upward")], horizontal=True).startswith(("Vers le bas", "Downward"))
    zero = _window_inputs(tr, ("Zéro (s)", "Zero (s)"), f"bp_{kind}_zero", .03 if not is_wc else .09, .1 if not is_wc else .099)
    peak = _window_inputs(tr, ("Pic (s)", "Peak (s)"), f"bp_{kind}_peak", .108 if not is_wc else .1, .14 if not is_wc else .13)
    params = dict(kind=kind, interval_s=interval, induction_min=induction, auto_induction=params_auto_induction, bin_min=bin_min, normalization_min=norm,
                  late_window_min=late, negative=negative, zero_s=zero, peak_s=peak)
    if not is_wc:
        params["cnqx_last_n"] = int(st.number_input(tr("Sweeps CNQX : les N derniers du fichier post", "CNQX sweeps: last N of the post file"),
                                                    min_value=1, value=5))
        params["auto_washin"] = st.checkbox(tr("Exclure l’arrivée du CNQX (détection automatique, marge de 15 sweeps)",
                                               "Exclude the CNQX wash-in (automatic detection, 15-sweep margin)"), True)
        params["fv_s"] = _window_inputs(tr, ("Volée de fibres (s)", "Fibre volley (s)"), "bp_fv", .101, .1035) \
            if st.checkbox(tr("Mesurer la volée de fibres", "Measure the fibre volley"), False) else None
    else:
        params["peak_avg_ms"] = st.number_input(tr("Moyenne autour du pic (± ms)", "Average around the peak (± ms)"), min_value=0., value=.2)
        params["ppr_s"] = _window_inputs(tr, ("Pic 2 (s)", "Peak 2 (s)"), "bp_ppr", .15, .18) \
            if st.checkbox(tr("Paires de pulses (PPR)", "Paired pulses (PPR)"), False) else None
        tp_mode = st.radio(tr("Test pulse", "Test pulse"), [tr("Détecté dans la commande de chaque fichier", "Detected from each file's command"),
                                                           tr("Fenêtre et amplitude communes", "Shared window and amplitude"),
                                                           tr("Aucun", "None")], horizontal=True)
        params["test_pulse"] = "auto" if tp_mode.startswith(("Détecté", "Detected")) else None
        if tp_mode.startswith(("Fenêtre", "Shared")):
            tp = _window_inputs(tr, ("Test pulse (s)", "Test pulse (s)"), "bp_tp", .02, .07)
            params["test_pulse"] = (tp[0], tp[1], st.number_input(tr("Amplitude du pulse (mV)", "Pulse amplitude (mV)"), value=-5.))
        params["rs_tolerance_pct"] = st.number_input(tr("Tolérance de variation de Rs (%)", "Rs change tolerance (%)"), min_value=1., value=20.)
        params["exclude_flagged"] = st.checkbox(tr("Exclure les sweeps hors tolérance", "Exclude out-of-tolerance sweeps"), False)

    identities = [dict(baseline=r.Baseline, post=r.Post, baseline_sha256=digest(base_by_name[r.Baseline].getvalue()),
                       post_sha256=digest(post_by_name[r.Post].getvalue())) for r in pairs.itertuples()]
    settings = dict(params, pairs=pairs.to_dict("records"), sources=identities)
    signature = str(settings)
    if st.button(tr("Analyser les paires", "Analyze pairs"), type="primary"):
        summaries, courses, log = [], [], []
        progress = st.progress(0.)
        for i, row in enumerate(pairs.itertuples()):
            meta = dict(Condition=row.Condition, Animal_ID=row.Animal_ID, Cell_ID=row.Cell_ID)
            try:
                abf_b = read_abf(base_by_name[row.Baseline].getvalue())
                abf_p = read_abf(post_by_name[row.Post].getvalue())
                t, base, base_cmd = _sweeps(abf_b)
                _, post, post_cmd = _sweeps(abf_p)
                notes = []
                pair_induction = induction
                if params["auto_induction"]:
                    found = induction_from_timestamps(abf_b, abf_p, interval)
                    if found is None:
                        notes.append(tr("heures des fichiers incohérentes : durée d’induction par défaut", "inconsistent file times: default induction duration"))
                    else:
                        pair_induction = found
                if not is_wc:
                    n_cnqx = params["cnqx_last_n"]
                    if len(post) <= n_cnqx:
                        raise ValueError(tr("le fichier post ne contient pas de sweeps avant la référence CNQX",
                                            "the post file has no sweeps before the CNQX reference"))
                    post_end = len(post) - n_cnqx
                    if params["auto_washin"]:
                        washin = detect_cnqx_washin(t, post, zero, peak, negative=negative, n_template=n_cnqx)
                        if washin is None:
                            notes.append(tr("arrivée du CNQX non détectée : tous les sweeps avant la référence sont gardés",
                                            "CNQX wash-in not detected: every sweep before the reference is kept"))
                        else:
                            post_end = max(1, washin - 15)
                    course, _ = analyze_fepsp_pair(t, base, post, range(len(post) - n_cnqx, len(post)), zero_win=zero,
                                                   peak_win=peak, negative=negative, fv_win=params["fv_s"],
                                                   sweep_interval_s=interval, induction_min=pair_induction,
                                                   post_idx=range(0, post_end))
                    measures = [m for m in ("Amp", "Charge", "Slope", "FV") if f"{m}_raw" in course]
                    usable = []
                    for m in measures:
                        try:
                            normalize_columns(course, norm, [m]); usable.append(m)
                        except ValueError:
                            notes.append(tr(f"{m} non normalisable", f"{m} not normalizable"))
                    if "Amp" not in usable:
                        raise ValueError(tr("pas de réponse exploitable dans la fenêtre de référence",
                                            "no usable response in the reference window"))
                    course, refs = normalize_columns(course, norm, usable)
                    summary = summarize_fepsp(course, usable, norm, late, refs)
                else:
                    tp = params["test_pulse"]
                    if tp == "auto":
                        found = detect_test_pulse(t, base_cmd[0]) if base_cmd[0] is not None else None
                        if found is None:
                            raise ValueError(tr("test pulse introuvable dans la commande", "test pulse not found in the command"))
                        tp = (found[0], found[1], None)
                    def rows(ys, cs):
                        return [dict(Sweep=k, **measure_sweep(t[:len(y)], y, c, zero_win=zero, peak_win=peak, inward=negative,
                                                              peak_avg_ms=params["peak_avg_ms"], ppr_win=params["ppr_s"],
                                                              test_pulse=tp)) for k, (y, c) in enumerate(zip(ys, cs))]
                    course = build_time_course(rows(base, base_cmd), rows(post, post_cmd), interval, pair_induction)
                    course, refs = normalize_and_flag(course, norm, rs_tolerance_pct=params["rs_tolerance_pct"],
                                                      exclude_flagged=params["exclude_flagged"])
                    summary = cell_summary(course, norm, late, refs, rs_tolerance_pct=params["rs_tolerance_pct"])
                    if summary.get("Rs_stable") is False:
                        notes.append(tr("Rs instable", "unstable Rs"))
                if summary["N_sweeps_late"] == 0:
                    notes.append(tr("aucun sweep dans la fenêtre tardive", "no sweep in the late window"))
                summaries.append(dict(meta, Baseline_File=row.Baseline, Post_File=row.Post, Induction_min=round(pair_induction, 2),
                                      **({"Post_sweeps_used": int(course.Phase.eq("post").sum())} if not is_wc else {}), **summary))
                courses.append(course.assign(**meta, Source_File=row.Baseline))
                log.append(dict(Baseline=row.Baseline, Post=row.Post, status="ok" if not notes else "warning",
                                message="; ".join(notes)))
            except Exception as exc:
                log.append(dict(Baseline=row.Baseline, Post=row.Post, status="error", message=str(exc)))
            progress.progress((i + 1) / len(pairs))
        st.session_state[f"bp_{kind}_results"] = (signature, pd.DataFrame(summaries),
                                                  pd.concat(courses, ignore_index=True) if courses else pd.DataFrame(),
                                                  pd.DataFrame(log))
    saved = st.session_state.get(f"bp_{kind}_results")
    if not saved or saved[0] != signature:
        st.info(tr("Lancez l’analyse avec ces réglages.", "Run the analysis with these settings.")); st.stop()
    _, summary, sweeps, log = saved
    st.subheader(tr("Journal", "Log"))
    st.dataframe(log, width="stretch")
    if summary.empty:
        st.error(tr("Aucune paire analysée avec succès.", "No pair was analyzed successfully.")); st.stop()
    st.subheader(tr("Résumé par cellule (pour la page Statistiques)", "Per-cell summary (for the Statistics page)"))
    st.dataframe(summary, width="stretch")
    main = "Amp" if is_wc else "Charge"  # fEPSP: charge is the main measure
    units, pop = population_time_course(sweeps, main, bin_min, "Cell_ID")
    fig, ax = plt.subplots(figsize=(11, 4.5))
    colors = plt.get_cmap("tab10")
    for k, condition in enumerate(pd.unique(pop.Condition)):
        for _, u in units.loc[units.Condition.eq(condition)].groupby("Unit"):
            ax.plot(u.Time_min, u[f"{main}_norm"], color=colors(k % 10), alpha=.25, lw=.8)
        s = pop.loc[pop.Condition.eq(condition)]
        ax.errorbar(s.Time_min, s.Mean, yerr=s.SEM, fmt="o", ms=4, capsize=2, color=colors(k % 10), label=str(condition))
    ax.axhline(100, color="gray", ls="--", lw=1)
    ax.axvspan(*late, color="#d62728", alpha=.06)
    ax.set(xlabel=tr("Temps (min)", "Time (min)"), ylabel=tr(f"{MEASURE_LABELS[main][0]} (% baseline)", f"{MEASURE_LABELS[main][1]} (% baseline)"))
    ax.legend(frameon=False)
    ax.spines[["top", "right"]].set_visible(False)
    fig.tight_layout()
    st.pyplot(fig)
    st.caption(tr("Aperçu par cellule (moyenne ± SEM des cellules). Pour une figure par animal, chargez le fichier des sweeps dans la page Courbes de population.",
                  "Per-cell preview (mean ± SEM of cells). For a per-animal figure, load the sweep file into the Population curves page."))
    archive = session_compute(f"bp_{kind}_archive", signature,
                              lambda: bundle({"summary": summary, "sweeps": sweeps, "processing_log": log},
                                             {"plasticity_batch": fig}, settings))
    st.download_button(tr("Télécharger : résumé, sweeps, journal, figure et paramètres (ZIP)",
                          "Download: summary, sweeps, log, figure and settings (ZIP)"),
                       archive, f"plasticity_batch_{kind}.zip", mime="application/zip")
    st.download_button(tr("Sweeps de toutes les cellules (CSV, pour les courbes de population)",
                          "Sweeps of every cell (CSV, for population curves)"),
                       sweeps.to_csv(index=False), f"plasticity_batch_{kind}_Sweeps.csv")
    plt.close(fig)
