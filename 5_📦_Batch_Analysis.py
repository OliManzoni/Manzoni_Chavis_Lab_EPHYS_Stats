"""Batch analysis using the same numerical functions as individual pages."""
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
import streamlit as st
from ephys_i18n import localize
from ephys_analysis import read_abf, analyze_spikes, analyze_spontaneous, detect_step_window
from ephys_io import digest, bundle
from ephys_ui import session_compute
from ephys_tutorials import render_beginner_guide

lang = st.session_state.get("global_language", "Français")
en = lang != "Français"
def tr(fr, english):
    return localize(english, lang) if en else fr

render_beginner_guide("batch", lang)
st.title(tr("📦 Analyse de plusieurs enregistrements", "📦 Batch analysis"))
analysis_labels = {
    tr("Potentiels d’action", "Action potentials"): "spikes",
    "sEPSC AMPA": "ampa",
    "sIPSC GABA": "gaba",
    tr("Plasticité fEPSP (paires baseline/post)", "fEPSP plasticity (baseline/post pairs)"): "fepsp",
    tr("Plasticité EPSC en cellule entière (paires)", "Whole-cell EPSC plasticity (pairs)"): "wc",
}
analysis_label = st.selectbox(tr("Type d’analyse", "Analysis type"), list(analysis_labels))
analysis = analysis_labels[analysis_label]
if analysis in ("fepsp", "wc"):
    from plasticity_pages import render_batch
    render_batch(analysis, tr)
    st.stop()
files = st.file_uploader(tr("Fichiers ABF", "ABF files"), type=["abf"], accept_multiple_files=True)
if not files:
    st.info(tr("Chargez un ou plusieurs fichiers ABF.", "Upload one or more ABF files."))
    st.stop()
if len({f.name for f in files}) != len(files):
    st.error(tr("Les noms des fichiers doivent être distincts.", "File names must be unique."))
    st.stop()

metadata = st.data_editor(
    pd.DataFrame([dict(File=f.name, Condition=tr("Groupe 1", "Group 1"), Animal_ID="", Cell_ID=f.name.removesuffix(".abf")) for f in files]),
    disabled=["File"], hide_index=True, key="batch_metadata",
)
params = {}
all_sweeps = None
auto_window = False
if analysis == "spikes":
    params["spike_threshold"] = st.number_input(tr("Seuil de détection (mV)", "Detection threshold (mV)"), value=0.)
    params["dvdt_threshold"] = st.number_input(tr("Seuil dV/dt (mV/ms)", "dV/dt threshold (mV/ms)"), value=15.)
    w1, w2 = st.columns(2)
    win_start_ms = w1.number_input(tr("Début de l’injection (ms)", "Injection start (ms)"), min_value=1., value=100., step=10.)
    win_end_ms = w2.number_input(tr("Fin de l’injection (ms)", "Injection end (ms)"), min_value=2., value=600., step=10.)
    if win_start_ms >= win_end_ms:
        st.error(tr("Le début doit précéder la fin.", "Start must precede end.")); st.stop()
    params["window_s"] = (win_start_ms/1000, win_end_ms/1000)
    auto_window = st.checkbox(tr("Fenêtre lue dans le protocole de chaque fichier (sinon fenêtre ci-dessus)",
                                 "Window read from each file's protocol (otherwise the window above)"), True)
    params["depol_block_mv"] = st.number_input(tr("Seuil du bloc de dépolarisation (mV)", "Depolarization-block threshold (mV)"), value=-45.)
    st.caption(tr("Comme la page individuelle : fenêtre lue dans le protocole de chaque fichier (la fenêtre ci-dessus sert si la commande n’est pas enregistrée), bloc de dépolarisation à −45 mV. La fenêtre utilisée figure dans le résumé.",
                  "As on the individual page: window read from each file's protocol (the window above applies when the command is not recorded), depolarization block at −45 mV. The window used is reported in the summary."))
else:
    outward = False
    if analysis == "gaba":
        polarities = [tr("Entrant", "Inward"), tr("Sortant", "Outward")]
        outward = st.radio(tr("Polarité du courant", "Current polarity"), polarities, horizontal=True) == polarities[1]
    params["dynamic"] = st.checkbox(tr("Retirer la ligne de base par médiane glissante (0,5 s)", "Remove baseline with a rolling median (0.5 s)"), True)
    params["use_bessel"] = st.checkbox(tr("Filtre Bessel", "Bessel filter"), True)
    params["cutoff"] = st.number_input(tr("Fréquence de coupure (Hz)", "Cutoff frequency (Hz)"), min_value=1, value=2000)
    params["threshold"] = st.number_input(tr("Seuil Z-score", "Z-score threshold"), min_value=.1, value=3.)
    params["use_amp_filter"] = st.checkbox(tr("Filtrer l’amplitude", "Filter by amplitude"), True)
    params["amp_limit"] = st.number_input(tr("Amplitude minimale (pA)", "Minimum amplitude (pA)"), min_value=0., value=5. if (analysis == "gaba" and outward) else 10.)
    params["use_rise_filter"] = st.checkbox(tr("Filtrer le temps de montée", "Filter rise time"), True)
    params["rise_limit"] = st.number_input(tr("Temps de montée maximal (ms)", "Maximum rise time (ms)"), min_value=.01, value=4. if analysis == "ampa" else 5.)
    all_sweeps = st.checkbox(tr("Analyser tous les sweeps de chaque fichier", "Analyze every sweep of each file"), True,
                             help=tr("Sweeps mis bout à bout ; événements à moins de 20 ms d’une jonction écartés.",
                                     "Sweeps joined end to end; events within 20 ms of a junction discarded."))
    if analysis == "ampa":
        params["second_pass_factor"] = st.number_input(tr("Facteur d’amplitude de la 2e passe", "Second-pass amplitude factor"), min_value=.1, max_value=2., value=.75, step=.05,
                                                       help=tr("Seuil d’amplitude de la 2e passe = facteur × amplitude minimale.", "Second-pass amplitude limit = factor × minimum amplitude."))
    else:
        params["robust_z"] = st.checkbox(tr("Z-score robuste (médiane/MAD), comme l’AMPA", "Robust z-score (median/MAD), as for AMPA"), True)
    if analysis == "gaba":
        params["is_outward"] = outward
        params["use_decay_filter"] = st.checkbox(tr("Filtrer la durée équivalente charge/amplitude", "Filter charge/amplitude equivalent duration"), True)
        params["decay_limit"] = st.number_input(tr("Durée équivalente maximale (ms)", "Maximum equivalent duration (ms)"), min_value=.01, value=50.)
    st.caption(tr(
        "Comme les pages individuelles, l’analyse spontanée utilise le premier canal et, par défaut, tous les sweeps. Les résultats comprennent un résumé par cellule et les événements retenus.",
        "As on the individual pages, spontaneous-event analysis uses the first channel and, by default, every sweep. Results include a per-cell summary and retained events.",
    ))

identities = [dict(name=f.name, sha256=digest(f.getvalue())) for f in files]
settings = dict(analysis=analysis, parameters=params, metadata=metadata.to_dict("records"), sources=identities,
                all_sweeps=all_sweeps if analysis != "spikes" else None,
                window_from_protocol=auto_window if analysis == "spikes" else None)
signature = str(settings)
if st.button(tr("Analyser le lot", "Analyze batch"), type="primary"):
    summaries, details, log = [], {}, []
    progress = st.progress(0.)
    for i, f in enumerate(files):
        meta = metadata.iloc[i].to_dict()
        try:
            abf = read_abf(f.getvalue())
            if analysis == "spikes":
                if abf.sweepUnitsY != "mV":
                    raise ValueError(tr("Cette analyse attend une tension en mV.", "This analysis expects voltage in mV."))
                detected = detect_step_window(abf)
                file_params = dict(params, window_s=detected) if (auto_window and detected is not None) else params
                r = analyze_spikes(abf, **file_params)
                if detected is not None and max(abs(detected[0]-file_params["window_s"][0]), abs(detected[1]-file_params["window_s"][1])) > .002:
                    note = tr(f"protocole {detected[0]*1000:.1f}–{detected[1]*1000:.1f} ms différent de la fenêtre choisie",
                              f"protocol {detected[0]*1000:.1f}–{detected[1]*1000:.1f} ms differs from the chosen window")
                else:
                    note = ""
                duration = file_params["window_s"][1] - file_params["window_s"][0]
                summaries.append(dict(meta, Window_start_ms=round(file_params["window_s"][0]*1000, 2), Window_end_ms=round(file_params["window_s"][1]*1000, 2),
                                      Vrest_mV=r["v_rest_final"], Rin_MOhms=r["rin"], Tau_ms=r["tau"], Tau_fit_ms=r["tau_fit"],
                                      Rheobase_I_pA=r["rheo_i"]*(1000 if r["unit_i"] == "nA" else 1), Rheobase_mV=r["rheo_v"]))
                d = pd.DataFrame({
                    "Sweep": abf.sweepList, "I_inj": r["courants"], "Nb_Spikes": r["n_spikes"], "V_steady": r["v_stat"],
                    "V_threshold": r["v_thresh_list"], "AP_Amp": r["ap_amps"], "AP_Width_ms": r["ap_widths"],
                    "AP_Rise_ms": r["ap_rise"], "AP_Decay_ms": r["ap_decay"],
                    "AP_AHP": np.array(r["v_thresh_list"])-np.array(r["ap_ahp"]),
                    "Excluded_Depolarization_Block": r["is_excluded_list"], "Current_Unit": r["unit_i"],
                    "Duration_s": duration, "Frequency_Hz": np.array(r["n_spikes"])/duration,
                }).assign(**meta)
                details[f"file_{i+1}_All_Sweeps"] = d
                details[f"file_{i+1}_Sweeps"] = d.loc[~d.Excluded_Depolarization_Block]
            else:
                if abf.sweepUnitsY != "pA":
                    raise ValueError(tr("Cette analyse attend un courant en pA.", "This analysis expects current in pA."))
                applied = dict(params, cutoff=min(params["cutoff"], max(1, int(.95*abf.dataRate/2))))
                if analysis == "ampa":
                    r = analyze_spontaneous('ampa', abf, sweeps='all' if all_sweeps else [0], **applied)
                    if not r["has_waveforms"]:
                        raise ValueError(tr("Trop peu d’événements pour construire le gabarit AMPA ; aucune fréquence n’est estimée.", "Too few events to build an AMPA template; event frequency was not estimated."))
                    events, amp, charge = r["valid_ev_iter"], "amp_scaled", "charge_scaled"
                else:
                    r = analyze_spontaneous('gaba', abf, sweeps='all' if all_sweeps else [0], **applied)
                    events, amp, charge = r["valid_ev"], "amp", "area"
                d = pd.DataFrame(events)
                duration = r["duration_s"]
                summaries.append(dict(meta, N_Events=len(d), Frequency_Hz=len(d)/duration,
                                      Mean_Amplitude_pA=d[amp].mean() if len(d) else np.nan,
                                      Mean_Charge_fC=d[charge].mean() if len(d) else np.nan,
                                      Mean_Rise_ms=d["rise"].mean() if len(d) else np.nan,
                                      Applied_Cutoff_Hz=applied["cutoff"], Duration_s=duration, N_Sweeps=len(r["sweeps"])))
                details[f"file_{i+1}_Events"] = d.assign(**meta)
            log.append(dict(File=f.name, status="ok", message=note if analysis == "spikes" else ""))
        except Exception as exc:
            log.append(dict(File=f.name, status="failed", message=str(exc)))
        progress.progress((i+1)/len(files))

    st.session_state["batch_results"] = (signature, pd.DataFrame(summaries), details, pd.DataFrame(log))

saved = st.session_state.get("batch_results")
if not saved or saved[0] != signature:
    st.info(tr("Lancez l’analyse du lot pour ces paramètres.", "Run the batch analysis with these settings."))
    st.stop()
_, summary, details, log = saved
st.subheader(tr("Journal de traitement", "Processing log"))
st.dataframe(log, width="stretch")
if summary.empty:
    st.error(tr("Aucun enregistrement analysé avec succès.", "No recordings were analyzed successfully."))
    st.stop()
st.subheader(tr("Résumé des enregistrements", "Recording summary"))
st.dataframe(summary, width="stretch")
figures = {}
metric = "Rin_MOhms" if analysis == "spikes" else "Frequency_Hz"
fig, ax = plt.subplots(figsize=(max(6, min(14, len(summary)*.5)), 4))
ax.plot(np.arange(len(summary)), summary[metric], "o", color="#176b87")
ax.set(
    xticks=np.arange(len(summary)),
    xticklabels=summary.Cell_ID,
    ylabel=metric,
    title=tr("Résumé du lot — valeurs individuelles", "Batch summary — individual values"),
)
ax.tick_params(axis="x", rotation=60)
fig.tight_layout()
st.pyplot(fig)
figures["batch_summary"] = fig
archive = session_compute("batch_archive", signature, lambda: bundle(dict(details, summary=summary, processing_log=log), figures, settings))
st.download_button(
    tr("Télécharger le lot : résultats, figure et paramètres", "Download batch: results, figure, and settings"),
    archive, "ephys_batch.zip", mime="application/zip",
)
plt.close(fig)
