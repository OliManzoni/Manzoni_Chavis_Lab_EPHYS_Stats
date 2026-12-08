"""Shared Streamlit page for drug applications (agonist / antagonist) on evoked responses.

``render('wc')``: whole-cell evoked EPSCs in voltage clamp. ``render('fepsp')``: field EPSPs.
One application, or cumulative increasing concentrations with a Hill fit.
"""
import json
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
import streamlit as st

from ephys_analysis import read_abf
from ephys_io import digest, bundle
from ephys_pharmacology import (sweep_table, validate_protocol, assign_phases, phase_windows, summarize_phases,
                                normalize_to_baseline, hill, fit_hill, cell_summary)
from ephys_plasticity import (detect_test_pulse, measure_sweep, fepsp_measure, slope_window, guess_current_channel,
                              detect_stimuli_in_sweeps, stimulus_present, stimulation_end, default_windows, _window,
                              detect_cnqx_washin)
from ephys_ui import recording_metadata, session_compute, show_figure
from ephys_tutorials import render_beginner_guide

PHASE_COLORS = ['#1f77b4', '#d62728', '#ff7f0e', '#9467bd', '#8c564b', '#e377c2', '#17becf', '#bcbd22']


def _command_of(abf, sweep):
    for ch in range(abf.channelCount):
        abf.setSweep(sweep, channel=ch)
        command = np.asarray(abf.sweepC, float)
        if abf.sweepUnitsC == 'mV' and np.ptp(command) > 0:
            return command
    return None


def render(kind):
    lang = st.session_state.get('global_language', 'Français')
    en = lang == 'English'
    tr = lambda fr, english: english if en else fr
    wc = kind == 'wc'
    key = f'ph_{kind}'

    st.title(tr('💊 Pharmacologie — EPSC en cellule entière', '💊 Pharmacology — whole-cell EPSCs') if wc else
             tr('💊 Pharmacologie — fEPSP', '💊 Pharmacology — fEPSPs'))
    st.caption(tr(
        "Effet d’un agoniste ou d’un antagoniste sur la réponse évoquée : application unique (avec ou sans lavage) ou doses "
        "cumulées croissantes, avec ajustement d’une courbe dose-réponse (Hill). Un ou plusieurs fichiers ABF, mis bout à bout "
        "dans l’ordre de leurs heures de début.",
        "Effect of an agonist or antagonist on the evoked response: single application (with or without washout) or cumulative "
        "increasing doses, with a dose-response (Hill) fit. One or several ABF files, joined in the order of their start times."))
    render_beginner_guide('pharma', lang)

    # --- 1. Files --------------------------------------------------------------------------
    st.sidebar.header(tr('📂 1. Fichiers', '📂 1. Files'))
    files = st.sidebar.file_uploader(tr('Enregistrement(s) .abf', 'Recording(s) .abf'), type=['abf'],
                                     accept_multiple_files=True, key=f'{key}_files')
    if not files:
        st.info(tr("Chargez l’enregistrement : un seul fichier continu, ou plusieurs fichiers successifs (baseline, application, lavage…).",
                   "Upload the recording: one continuous file, or several successive files (baseline, application, washout…)."))
        st.stop()
    payloads = [(f.name, f.getvalue()) for f in files]
    ids = [digest(p) for _, p in payloads]
    try:
        abfs = [session_compute(f'{key}_abf_{i}', ids[i], lambda p=p: read_abf(p)) for i, (_, p) in enumerate(payloads)]
    except Exception as exc:
        st.error(tr(f'Lecture ABF impossible : {exc}', f'Could not read ABF: {exc}'))
        st.stop()
    metadata = recording_metadata(key, sorted(n for n, _ in payloads)[0])
    table = sweep_table([(a, n) for a, (n, _) in zip(abfs, payloads)])
    n_sweeps = len(table)
    order = table.drop_duplicates('File')[['File', 'Global']]
    if len(files) > 1:
        st.caption(tr('Ordre des fichiers (heure de début) : ', 'File order (start time): ') +
                   ' → '.join(f"{r.File} (sweeps {r.Global}–{r.Global + int((table.File == r.File).sum()) - 1})" for r in order.itertuples()))

    n_channels = min(a.channelCount for a in abfs)
    first = abfs[int(table.FileIndex.iloc[0])]
    force_current = False
    channel = 0
    if n_channels > 1:
        guessed = None
        if wc:
            chans = []
            for ch in range(n_channels):
                first.setSweep(0, channel=ch)
                chans.append(np.asarray(first.sweepY, float))
            guessed = guess_current_channel(chans, _command_of(first, 0))
        names = [f"{ch} — {first.adcNames[ch]} [{first.adcUnits[ch]}]" for ch in range(n_channels)]
        channel = st.sidebar.selectbox(tr('Canal analysé', 'Analyzed channel'), range(n_channels), index=guessed or 0,
                                       format_func=lambda ch: names[ch], key=f'{key}_channel')
    first.setSweep(0, channel=channel)
    unit_y = first.sweepUnitsY
    if wc and unit_y not in ('pA', 'nA'):
        force_current = st.sidebar.checkbox(tr(f"Ce canal est un courant en pA (étiquette « {unit_y} » erronée)",
                                               f"This channel is a current in pA (“{unit_y}” label wrong)"), value=n_channels > 1,
                                            key=f'{key}_force')
        if not force_current:
            st.error(tr(f"Courant attendu en pA ou nA (unité lue : {unit_y}).", f"Current expected in pA or nA (read: {unit_y})."))
            st.stop()
    y_unit = 'pA' if wc else (unit_y or 'mV')

    def sweep_data(g):
        row = table.iloc[int(g)]
        abf = abfs[int(row.FileIndex)]
        abf.setSweep(int(row.Sweep), channel=channel)
        scale = 1000.0 if wc and abf.sweepUnitsY == 'nA' and not force_current else 1.0
        return np.asarray(abf.sweepX, float), np.asarray(abf.sweepY, float) * scale, (_command_of(abf, int(row.Sweep)) if wc else None)

    def mean_trace(globals_, zero=None):
        traces = [sweep_data(g)[1] for g in globals_]
        n = min(len(x) for x in traces)
        t = sweep_data(globals_[0])[0][:n]
        m = np.mean([x[:n] for x in traces], axis=0)
        if zero is not None:
            m = m - m[_window(t, *zero)].mean()
        return t, m

    # --- 2. Drug and protocol ----------------------------------------------------------------
    st.sidebar.header(tr('💊 2. Molécule et protocole', '💊 2. Drug and protocol'))
    drug = st.sidebar.text_input(tr('Molécule', 'Drug'), '', placeholder='ex. WIN55,212-2', key=f'{key}_drug')
    unit = st.sidebar.selectbox(tr('Unité de concentration', 'Concentration unit'), ['nM', 'µM', 'mM', 'pM'], index=1, key=f'{key}_unit')
    mode = st.sidebar.radio(tr('Protocole', 'Protocol'), [tr('Application unique', 'Single application'),
                                                           tr('Doses cumulées croissantes', 'Cumulative increasing doses')], key=f'{key}_mode')
    cumulative = mode.startswith(('Doses', 'Cumulative'))
    st.sidebar.caption(tr(f'Sweeps numérotés de 0 à {n_sweeps - 1}, tous fichiers confondus.',
                          f'Sweeps numbered 0 to {n_sweeps - 1} across all files.'))
    washout = None
    if not cumulative:
        c1, c2 = st.sidebar.columns(2)
        start = c1.number_input(tr('Début (sweep)', 'Start (sweep)'), 1, n_sweeps - 1, min(n_sweeps - 1, max(1, n_sweeps // 3)), key=f'{key}_start')
        conc = c2.number_input(tr(f'Concentration ({unit})', f'Concentration ({unit})'), min_value=0.0, value=1.0, format='%g', key=f'{key}_conc')
        steps = [(int(start), float(conc))]
    else:
        default = pd.DataFrame({tr('Sweep de début', 'Start sweep'): [n_sweeps // 4, n_sweeps // 2, 3 * n_sweeps // 4],
                                tr(f'Concentration ({unit})', f'Concentration ({unit})'): [0.1, 1.0, 10.0]})
        edited = st.sidebar.data_editor(default, num_rows='dynamic', key=f'{key}_steps', hide_index=True)
        edited = edited.dropna()
        steps = [(int(s), float(c)) for s, c in edited.itertuples(index=False)]
    if st.sidebar.checkbox(tr("L’application se termine (lavage)", 'The application ends (washout)'), value=False, key=f'{key}_has_wash'):
        washout = int(st.sidebar.number_input(tr('Début du lavage (sweep)', 'Washout start (sweep)'), 1, n_sweeps - 1,
                                              min(n_sweeps - 1, (steps[-1][0] if steps else 0) + max(1, n_sweeps // 4)), key=f'{key}_wash'))
    window_min = st.sidebar.number_input(tr('Fenêtre d’état stable (dernières min de chaque phase)', 'Steady-state window (last min of each phase)'),
                                         min_value=0.5, value=5.0, step=0.5, key=f'{key}_window')
    error = validate_protocol(steps, washout, n_sweeps)
    if error:
        st.error(error.split(' / ')[1] if en and ' / ' in error else error.split(' / ')[0])
        st.stop()
    drug_label = drug.strip() or tr('Molécule', 'Drug')

    # --- 3. Measurements ---------------------------------------------------------------------
    st.sidebar.header(tr('📏 3. Mesures (s)', '📏 3. Measurements (s)'))
    length = float(min(a.sweepLengthSec for a in abfs))
    base_globals = list(range(0, steps[0][0]))
    t0, _, cmd0 = sweep_data(0)
    tp0 = detect_test_pulse(t0, cmd0) if cmd0 is not None else None
    exclude = [(tp0[0] - .001, tp0[0] + .003), (tp0[1] - .001, tp0[1] + .003)] if tp0 else []
    stimuli = session_compute(f'{key}_stimuli', f'{ids}-{channel}-{force_current}',
                              lambda: detect_stimuli_in_sweeps(t0, [sweep_data(g)[1] for g in base_globals[-min(60, len(base_globals)):]], exclude=exclude))
    aw = default_windows(stimuli, length, epsc_ms=25.0 if wc else 15.0) or dict(
        zero=(min(.09, length / 3), min(.099, length / 3 + .009)), peak=(min(.1, length / 2), min(.13, length / 2 + .03)), peak2=None)
    if stimuli:
        st.sidebar.caption(tr('Stimulation détectée à ' + ', '.join(f'{x*1000:.1f}' for x in stimuli) + ' ms.',
                              'Stimulation detected at ' + ', '.join(f'{x*1000:.1f}' for x in stimuli) + ' ms.'))
    pol = st.sidebar.radio(tr('Polarité de la réponse', 'Response polarity'),
                           [tr('Vers le bas', 'Downward'), tr('Vers le haut', 'Upward')], key=f'{key}_pol')
    downward = pol.startswith(('Vers le bas', 'Downward'))
    c9, c10 = st.sidebar.columns(2)
    zero_win = (c9.number_input(tr('Zéro : début', 'Zero: start'), value=round(aw['zero'][0], 4), format='%.4f', key=f'{key}_z0'),
                c10.number_input(tr('Zéro : fin', 'Zero: end'), value=round(aw['zero'][1], 4), format='%.4f', key=f'{key}_z1'))
    c11, c12 = st.sidebar.columns(2)
    peak_win = (c11.number_input(tr('Pic : début', 'Peak: start'), value=round(aw['peak'][0], 4), format='%.4f', key=f'{key}_p0'),
                c12.number_input(tr('Pic : fin', 'Peak: end'), value=round(aw['peak'][1], 4), format='%.4f', key=f'{key}_p1'))
    ppr_win = test_pulse = fv_win = cnqx = None
    rs_tol, exclude_flagged = 20.0, False
    if wc:
        if st.sidebar.checkbox(tr('Paires de pulses (PPR)', 'Paired pulses (PPR)'), value=bool(aw['peak2']), key=f'{key}_ppr'):
            p2 = aw['peak2'] or (min(.15, length * .6), min(.18, length * .6 + .03))
            c13, c14 = st.sidebar.columns(2)
            ppr_win = (c13.number_input(tr('Pic 2 : début', 'Peak 2: start'), value=round(p2[0], 4), format='%.4f', key=f'{key}_q0'),
                       c14.number_input(tr('Pic 2 : fin', 'Peak 2: end'), value=round(p2[1], 4), format='%.4f', key=f'{key}_q1'))
        if st.sidebar.checkbox(tr('Mesurer Rs, Rm et Ihold sur le test pulse', 'Measure Rs, Rm and Ihold from the test pulse'),
                               value=tp0 is not None, key=f'{key}_tp'):
            c15, c16 = st.sidebar.columns(2)
            tps = c15.number_input(tr('Pulse : début', 'Pulse: start'), value=float(tp0[0]) if tp0 else .02, format='%.4f', key=f'{key}_t0')
            tpe = c16.number_input(tr('Pulse : fin', 'Pulse: end'), value=float(tp0[1]) if tp0 else .07, format='%.4f', key=f'{key}_t1')
            dv = None if cmd0 is not None else st.sidebar.number_input(tr('Amplitude du pulse (mV)', 'Pulse amplitude (mV)'), value=-5.0, key=f'{key}_dv')
            test_pulse = (tps, tpe, dv)
            rs_tol = st.sidebar.number_input(tr('Tolérance de variation de Rs (%)', 'Rs change tolerance (%)'), min_value=1.0, value=20.0, key=f'{key}_rstol')
            exclude_flagged = st.sidebar.checkbox(tr('Exclure les sweeps hors tolérance', 'Exclude out-of-tolerance sweeps'), value=False, key=f'{key}_rsex')
    else:
        if st.sidebar.checkbox(tr('Mesurer la volée de fibres', 'Measure the fibre volley'), value=False, key=f'{key}_fv'):
            c13, c14 = st.sidebar.columns(2)
            s0 = stimuli[0] if stimuli else peak_win[0] - .003
            fv_win = (c13.number_input(tr('Volée : début', 'Volley: start'), value=round(s0 + .0008, 4), format='%.4f', key=f'{key}_f0'),
                      c14.number_input(tr('Volée : fin', 'Volley: end'), value=round(min(peak_win[0], s0 + .003), 4), format='%.4f', key=f'{key}_f1'))
        if st.sidebar.checkbox(tr('Soustraire une référence CNQX (fin d’enregistrement)', 'Subtract a CNQX reference (end of recording)'),
                               value=False, key=f'{key}_cnqx'):
            last_app = steps[-1][0]
            tail = list(range(last_app, n_sweeps))
            proposed = session_compute(f'{key}_washin', f'{ids}-{channel}-{zero_win}-{peak_win}-{downward}-{last_app}',
                                       lambda: detect_cnqx_washin(t0, [sweep_data(g)[1] for g in tail], zero_win, peak_win, negative=downward))
            c15, c16 = st.sidebar.columns(2)
            cnqx_start = int(c15.number_input(tr('CNQX : arrivée (sweep)', 'CNQX: wash-in (sweep)'), 1, n_sweeps - 1,
                                              last_app + proposed if proposed is not None else max(1, n_sweeps - 10), key=f'{key}_c0'))
            n_tpl = int(c16.number_input(tr('Gabarit : derniers sweeps', 'Template: last sweeps'), 1, 50, 5, key=f'{key}_c1'))
            st.sidebar.caption(tr('Les sweeps à partir de l’arrivée du CNQX sont exclus de l’analyse ; le gabarit est la moyenne des derniers sweeps.' +
                                  (' Arrivée proposée d’après la chute de la réponse.' if proposed is not None else ''),
                                  'Sweeps from the CNQX wash-in on are excluded from the analysis; the template is the mean of the last sweeps.' +
                                  (' Wash-in proposed from the response drop.' if proposed is not None else '')))
            cnqx = (cnqx_start, n_sweeps - n_tpl)
    bin_min = st.sidebar.number_input(tr('Taille des bins (min)', 'Bin size (min)'), min_value=0.1, value=1.0, step=0.5, key=f'{key}_bin')
    for a, b, name in [zero_win + ('zero',), peak_win + ('peak',)] + ([ppr_win + ('PPR',)] if ppr_win else []) + \
            ([fv_win + ('FV',)] if fv_win else []) + ([test_pulse[:2] + ('test pulse',)] if test_pulse else []):
        if not 0 <= a < b <= length:
            st.error(tr(f'Fenêtre {name} invalide ou hors du sweep (0–{length:.3f} s).', f'Invalid {name} window or outside the sweep (0–{length:.3f} s).'))
            st.stop()

    # --- Computation ---------------------------------------------------------------------------
    settings = dict(kind=kind, files=[n for n, _ in payloads], sha256=ids, channel=int(channel), channel_forced_pA=bool(force_current),
                    drug=drug_label, unit=unit, steps=steps, washout=washout, window_min=window_min,
                    downward=downward, zero_window_s=list(zero_win), peak_window_s=list(peak_win),
                    ppr_window_s=list(ppr_win) if ppr_win else None, test_pulse=list(test_pulse) if test_pulse else None,
                    fv_window_s=list(fv_win) if fv_win else None, cnqx_sweeps=list(cnqx) if cnqx else None,
                    rs_tolerance_pct=rs_tol, exclude_flagged=exclude_flagged)
    signature = json.dumps(settings, default=str)

    def compute():
        rows = []
        ref = mean_trace(list(range(cnqx[1], n_sweeps)))[1] if cnqx else None
        s_win = None
        if not wc:
            sign = -1.0 if downward else 1.0
            t_b, m_b = mean_trace(base_globals)
            if ref is not None:
                m_b = m_b[:len(ref)] - ref[:len(m_b)]
                t_b = t_b[:len(m_b)]
            m_b = sign * (m_b - m_b[_window(t_b, *zero_win)].mean())
            s_win = slope_window(t_b, m_b, peak_win)
        for g in range(n_sweeps):
            t, y, c = sweep_data(g)
            present = stimulus_present(t, y, stimuli[0], zero_win) if stimuli else True
            if wc:
                r = measure_sweep(t, y, c, zero_win=zero_win, peak_win=peak_win, inward=downward, ppr_win=ppr_win, test_pulse=test_pulse)
            else:
                n = min(len(t), len(ref)) if ref is not None else len(t)
                resp = y[:n] - ref[:n] if ref is not None else y[:n]
                r = fepsp_measure(t[:n], resp, zero_win, peak_win, negative=downward, raw=y[:n], fv_win=fv_win, slope_win=s_win)
            rows.append(dict(Global=g, Stimulated=bool(present), **r))
        return pd.DataFrame(rows), s_win

    try:
        meas, s_win = session_compute(f'{key}_course', signature, compute)
    except ValueError as exc:
        st.error(tr(f'Mesure impossible : {exc}', f'Measurement failed: {exc}'))
        st.stop()
    df = assign_phases(table, steps, washout).merge(meas, on='Global')
    if cnqx:
        df = df[df.Global < cnqx[0]].copy()
    df['Included'] = df.Stimulated
    stim_end = stimulation_end(df.Stimulated.tolist())
    if not df.Stimulated.all():
        st.warning(tr(f"{int((~df.Stimulated).sum())} sweeps sans artefact de stimulation" +
                      (f" (à partir du sweep {int(df.Global.iloc[stim_end + 1])} : la stimulation s’est probablement arrêtée)" if stim_end is not None else "") +
                      " : exclus des mesures.",
                      f"{int((~df.Stimulated).sum())} sweeps without stimulus artifact" +
                      (f" (from sweep {int(df.Global.iloc[stim_end + 1])} on: stimulation probably stopped)" if stim_end is not None else "") +
                      ": excluded from the measurements."))
    if wc:
        measures = ['Amp_raw', 'Charge_raw'] + (['PPR'] if ppr_win else []) + (['Rs_MOhm', 'Rm_MOhm'] if test_pulse else []) + ['Ihold_pA']
        absolute = ('Ihold_pA',)
        labels = {'Amp_raw': tr('Amplitude (pA)', 'Amplitude (pA)'), 'Charge_raw': tr('Charge (pC)', 'Charge (pC)'), 'PPR': 'PPR',
                  'Rs_MOhm': 'Rs (MΩ)', 'Rm_MOhm': 'Rm (MΩ)', 'Ihold_pA': 'Ihold (pA)'}
        main_options = ['Amp_raw', 'Charge_raw'] + (['PPR'] if ppr_win else [])
    else:
        measures = ['Charge_raw', 'Amp_raw', 'Slope_raw'] + (['FV_raw'] if fv_win else [])
        absolute = ()
        labels = {'Charge_raw': tr(f'Charge ({y_unit}·s)', f'Charge ({y_unit}·s)'), 'Amp_raw': tr(f'Amplitude ({y_unit})', f'Amplitude ({y_unit})'),
                  'Slope_raw': tr(f'Pente 20–80 % ({y_unit}/ms)', f'20–80% slope ({y_unit}/ms)'), 'FV_raw': tr(f'Volée ({y_unit})', f'Volley ({y_unit})')}
        main_options = ['Charge_raw', 'Amp_raw', 'Slope_raw']
    windows = phase_windows(df[df.Included], window_min)
    base_window = (windows[0][2], windows[0][3])
    if test_pulse:
        rs_ref = df.loc[df.Included & df.Time_min.between(*base_window), 'Rs_MOhm'].mean()
        df['Rs_change_pct'] = 100 * (df.Rs_MOhm - rs_ref) / rs_ref
        df['Rs_flag'] = df.Rs_change_pct.abs() > rs_tol
        if exclude_flagged:
            df['Included'] &= ~df.Rs_flag
            windows = phase_windows(df[df.Included], window_min)
    phases = summarize_phases(df, measures, windows, absolute=absolute)
    df = normalize_to_baseline(df, [m for m in measures if m not in absolute], base_window)
    main = st.selectbox(tr('Mesure principale', 'Main measure'), main_options, format_func=lambda m: labels[m], key=f'{key}_main')
    dose_rows = phases[phases.Phase.str.startswith('dose')]
    fit = fit_hill(dose_rows.Concentration, dose_rows[f'{main}_pct']) if len(dose_rows) >= 3 else None
    summary = dict(metadata, **cell_summary(phases, measures, drug_label, unit, absolute=absolute, fit=fit, fit_measure=main))
    summary_df = pd.DataFrame([summary])

    # --- Display ------------------------------------------------------------------------------
    last = dose_rows.iloc[-1]
    cols = st.columns(4)
    unit_main = labels[main].split('(')[-1].rstrip(')') if '(' in labels[main] else ''
    cols[0].metric(tr('Baseline', 'Baseline'), f"{phases.iloc[0][main]:.3g} {unit_main}")
    cols[1].metric(f"{drug_label} {last.Concentration:g} {unit}", f"{last[f'{main}_pct']:.0f} %")
    wash = phases[phases.Phase == 'washout']
    if len(wash):
        cols[2].metric(tr('Lavage', 'Washout'), f"{wash.iloc[0][f'{main}_pct']:.0f} %")
    if wc:
        cols[3].metric(tr('Variation de Ihold', 'Ihold change'), f"{last['Ihold_pA_change']:+.1f} pA")
    elif fit:
        cols[3].metric('EC50 / IC50', f"{fit['EC50']:.3g} {unit}")
    if test_pulse and df.loc[df.Included, 'Rs_flag'].any():
        st.caption(tr(f"{int((df.Rs_flag & df.Stimulated).sum())} sweeps hors tolérance Rs ({'exclus' if exclude_flagged else 'signalés, non exclus'}).",
                      f"{int((df.Rs_flag & df.Stimulated).sum())} sweeps outside the Rs tolerance ({'excluded' if exclude_flagged else 'flagged, not excluded'})."))

    tabs = st.tabs([tr('📌 Traces', '📌 Traces'), tr('📉 Décours temporel', '📉 Time course'), tr('📈 Normalisé', '📈 Normalized'),
                    tr('🧪 Dose-réponse', '🧪 Dose-response'), tr('💾 Export', '💾 Export'), tr('📖 Méthodes', '📖 Methods')])
    figures = {}

    def phase_name(phase, conc):
        if phase == 'baseline':
            return 'Baseline'
        if phase == 'washout':
            return tr('Lavage', 'Washout')
        return f'{drug_label} {conc:g} {unit}'

    def shade(ax):
        for k, (s, c) in enumerate(steps):
            stop = steps[k + 1][0] if k + 1 < len(steps) else (washout if washout is not None else n_sweeps - 1)
            t_a = df.loc[df.Global >= s, 'Time_min'].min()
            t_b = df.loc[df.Global <= stop, 'Time_min'].max()
            ax.axvspan(t_a, t_b, color='orange', alpha=.06 + .06 * k / max(1, len(steps) - 1))
            ax.text(t_a, 1.0, f' {c:g}', transform=ax.get_xaxis_transform(), va='top', fontsize=8, color='darkorange')
        for _, _, a, b, _ in windows:
            ax.axvspan(a, b, ymin=0, ymax=.04, color='black', alpha=.5)

    with tabs[0]:
        x_zoom = st.slider(tr('Zoom temporel (s)', 'Time zoom (s)'), 0.0, length,
                           (max(0.0, zero_win[0] - .005), min(length, (ppr_win or peak_win)[1] + .01)), key=f'{key}_xz')
        fig, ax = plt.subplots(figsize=(12, 4))
        for k, (phase, conc, a, b, _) in enumerate(windows):
            sel = df[(df.Phase == phase) & df.Included & df.Time_min.between(a, b)].Global.tolist()
            if not sel:
                continue
            t_m, y_m = mean_trace(sel, zero_win)
            ax.plot(t_m, y_m, lw=1.4, color=PHASE_COLORS[k % len(PHASE_COLORS)], label=phase_name(phase, conc))
        ax.axvspan(*zero_win, color='gray', alpha=.15)
        ax.axvspan(*peak_win, color='purple', alpha=.10)
        if ppr_win: ax.axvspan(*ppr_win, color='orange', alpha=.10)
        if fv_win: ax.axvspan(*fv_win, color='green', alpha=.10)
        if s_win is not None and all(np.isfinite(s_win)): ax.axvspan(*s_win, color='red', alpha=.12)
        ax.axhline(0, color='black', lw=.6)
        ax.set(xlim=x_zoom, xlabel=tr('Temps (s)', 'Time (s)'), ylabel=y_unit)
        ax.legend(fontsize=8)
        show_figure(fig, key=f'{key}_traces')
        st.caption(tr('Moyennes des fenêtres d’état stable de chaque phase, alignées sur la fenêtre zéro.' + (' Référence CNQX non soustraite sur ces traces.' if cnqx else ''),
                      'Means of the steady-state window of each phase, aligned on the zero window.' + (' CNQX reference not subtracted on these traces.' if cnqx else '')))
        st.markdown(tr('**Sweep par sweep**', '**Sweep by sweep**'))
        g = st.slider('Sweep', 0, n_sweeps - 1, int(steps[0][0]), key=f'{key}_viewer')
        t_v, y_v, _ = sweep_data(g)
        y_v = y_v - y_v[_window(t_v, *zero_win)].mean()
        info = df[df.Global == g]
        fig_v, ax_v = plt.subplots(figsize=(12, 3.2))
        ax_v.plot(t_v, y_v, color='black', lw=.8)
        ax_v.axvspan(*zero_win, color='gray', alpha=.15); ax_v.axvspan(*peak_win, color='purple', alpha=.10)
        if ppr_win: ax_v.axvspan(*ppr_win, color='orange', alpha=.10)
        ax_v.axhline(0, color='black', lw=.6)
        vis = y_v[(t_v >= x_zoom[0]) & (t_v <= x_zoom[1])]
        if vis.size:
            lo, hi = np.percentile(vis, [.5, 99.5]); pad = .15 * (hi - lo or 1); ax_v.set_ylim(lo - pad, hi + pad)
        ax_v.set(xlim=x_zoom, xlabel=tr('Temps (s)', 'Time (s)'), ylabel=y_unit)
        if len(info):
            r = info.iloc[0]
            ax_v.set_title(f"{r.File} #{r.Sweep} · {phase_name(r.Phase, r.Concentration)} · {r.Time_min:+.1f} min · "
                           f"{labels[main]} {r[main]:.3g}" + ('' if r.Included else tr(' · exclu', ' · excluded')))
        show_figure(fig_v, key=f'{key}_sweep')

    with tabs[1]:
        fig_r, axes = plt.subplots(len(measures), 1, figsize=(12, 2.4 * len(measures)), sharex=True)
        axes = np.atleast_1d(axes)
        for ax, m in zip(axes, measures):
            ok = df.Included
            ax.scatter(df.Time_min[ok], df[m][ok], s=10, color='black', alpha=.6)
            if (~ok).any():
                ax.scatter(df.Time_min[~ok], df[m][~ok], s=10, color='red', marker='x')
            shade(ax)
            ax.set_ylabel(labels[m], fontsize=9)
        axes[-1].set_xlabel(tr('Temps (min, 0 = 1re application)', 'Time (min, 0 = first application)'))
        fig_r.tight_layout()
        show_figure(fig_r, key=f'{key}_raw')
        figures['time_course'] = fig_r
        st.caption(tr('Bandes orange : applications (concentration en haut). Traits noirs en bas : fenêtres d’état stable. Croix rouges : sweeps exclus.',
                      'Orange bands: applications (concentration at the top). Black ticks at the bottom: steady-state windows. Red crosses: excluded sweeps.'))

    with tabs[2]:
        norm_measures = [m for m in measures if m not in absolute and m not in ('Rs_MOhm', 'Rm_MOhm')]
        use = df[df.Included].copy()
        use['Bin'] = np.floor(use.Time_min / bin_min) * bin_min
        bins = use.groupby('Bin')[[f'{m}_norm' for m in norm_measures]].agg(['mean', 'sem'])
        fig_n, axes = plt.subplots(len(norm_measures), 1, figsize=(12, 2.8 * len(norm_measures)), sharex=True)
        axes = np.atleast_1d(axes)
        for ax, m in zip(axes, norm_measures):
            ax.scatter(use.Time_min, use[f'{m}_norm'], s=6, color='lightgray')
            ax.errorbar(bins.index + bin_min / 2, bins[(f'{m}_norm', 'mean')], yerr=bins[(f'{m}_norm', 'sem')], fmt='o', ms=4, color='black', capsize=2)
            ax.axhline(100, color='red', ls='--', lw=1)
            shade(ax)
            ax.set_ylabel(labels[m].split('(')[0] + '(% baseline)', fontsize=9)
        axes[-1].set_xlabel(tr('Temps (min, 0 = 1re application)', 'Time (min, 0 = first application)'))
        fig_n.tight_layout()
        show_figure(fig_n, key=f'{key}_norm')
        figures['normalized'] = fig_n

    with tabs[3]:
        if len(dose_rows) < 2:
            st.info(tr('Une seule concentration : pas de courbe dose-réponse. Choisissez « Doses cumulées croissantes » dans le menu.',
                       'Single concentration: no dose-response curve. Choose “Cumulative increasing doses” in the sidebar.'))
        else:
            fig_d, ax_d = plt.subplots(figsize=(7, 4.5))
            ax_d.semilogx(dose_rows.Concentration, dose_rows[f'{main}_pct'], 'o', color='black', ms=7)
            ax_d.axhline(100, color='gray', ls='--', lw=1)
            if fit:
                cc = np.logspace(np.log10(dose_rows.Concentration.min()) - .5, np.log10(dose_rows.Concentration.max()) + .5, 200)
                ax_d.semilogx(cc, hill(cc, fit['EC50'], fit['Hill'], fit['Emax_pct']), color='#d62728')
                ax_d.set_title(f"EC50/IC50 = {fit['EC50']:.3g} {unit} · n = {fit['Hill']:.2f} · Emax = {fit['Emax_pct']:.0f} % · R² = {fit['R2']:.3f}", fontsize=10)
            ax_d.set(xlabel=f'[{drug_label}] ({unit})', ylabel=labels[main].split('(')[0] + '(% baseline)')
            show_figure(fig_d, key=f'{key}_dose')
            figures['dose_response'] = fig_d
            if not fit:
                st.caption(tr('Ajustement de Hill : au moins 3 concentrations nécessaires (ou ajustement impossible).',
                              'Hill fit: at least 3 concentrations needed (or the fit failed).'))
        st.dataframe(phases, width='stretch')

    with tabs[4]:
        st.dataframe(summary_df, width='stretch')
        stem = st.text_input(tr('Nom de base des fichiers', 'File name stem'),
                             value=f"{metadata['Cell_ID']}_{drug_label.replace(' ', '_')}_{'WC' if wc else 'fEPSP'}", key=f'{key}_stem')
        sweeps_export = df.assign(**metadata, Drug=drug_label, Concentration_unit=unit)
        phases_export = phases.assign(**metadata, Drug=drug_label, Concentration_unit=unit)
        st.download_button(tr('Résumé de la cellule (CSV, pour la page Statistiques)', 'Cell summary (CSV, for the Statistics page)'),
                           summary_df.to_csv(index=False), f'{stem}_Summary.csv', key=f'{key}_d1')
        st.download_button(tr('Effet par phase / concentration (CSV)', 'Effect per phase / concentration (CSV)'),
                           phases_export.to_csv(index=False), f'{stem}_Phases.csv', key=f'{key}_d2')
        st.download_button(tr('Mesures par sweep (CSV)', 'Per-sweep measurements (CSV)'), sweeps_export.to_csv(index=False), f'{stem}_Sweeps.csv', key=f'{key}_d3')
        archive = session_compute(f'{key}_archive', signature + json.dumps(metadata) + stem + main,
                                  lambda: bundle({f'{stem}_Summary': summary_df, f'{stem}_Phases': phases_export, f'{stem}_Sweeps': sweeps_export},
                                                 figures, dict(settings, metadata=metadata, main_measure=main)))
        st.download_button(tr('Dossier complet : CSV, figures et paramètres (ZIP)', 'Full package: CSV, figures and settings (ZIP)'),
                           archive, f'{stem}.zip', mime='application/zip', key=f'{key}_d4')

    with tabs[5]:
        st.markdown(tr("""
**Fichiers** : un ou plusieurs ABF, mis bout à bout dans l’ordre de leur heure de début. Les sweeps sont numérotés globalement et datés à partir de ces heures : les pauses entre fichiers sont du temps réel.

**Protocole** : chaque application commence au sweep indiqué. En doses cumulées, chaque concentration remplace la précédente (concentrations strictement croissantes). Le lavage, facultatif, commence au sweep indiqué. Temps 0 = début de la 1re application.

**État stable** : chaque phase est résumée sur ses dernières minutes (5 par défaut) : la baseline juste avant la 1re application, chaque concentration juste avant la suivante (ou le lavage, ou la fin), le lavage à la fin de l’enregistrement. Les effets sont exprimés en % de la baseline ; le courant de maintien (Ihold) en variation absolue (pA), car un agoniste peut induire un courant.

**Mesures** : identiques aux pages de plasticité (amplitude, charge, PPR, Rs/Rm/Ihold sur le test pulse en cellule entière ; charge, amplitude, pente 20–80 % dans une fenêtre fixe et volée de fibres en fEPSP, avec soustraction facultative d’une référence CNQX). Les fenêtres sont placées autour de l’artefact de stimulation détecté sur la baseline.

**Stimulation** : les sweeps sans artefact de stimulation sont exclus et signalés.

**Dose-réponse** : effet (% baseline) = 100 + (Emax − 100) · cⁿ / (cⁿ + EC50ⁿ), ajusté par moindres carrés sur au moins 3 concentrations. Pour une inhibition, Emax < 100 % et EC50 est l’IC50. Avec des doses cumulées, une désensibilisation ou une dérive de la réponse se confond avec l’effet des fortes doses : une baseline stable et un contrôle de durée équivalente sans molécule sont recommandés.

**Statistiques** : le résumé (une ligne par cellule ou tranche) se charge dans la page Statistiques ; pour une courbe de population, utilisez le tableau « Effet par phase / concentration » de chaque cellule.
""", """
**Files**: one or several ABF files, joined in the order of their start times. Sweeps are numbered globally and timed from those start times: gaps between files are real time.

**Protocol**: each application starts at the given sweep. With cumulative doses, each concentration replaces the previous one (strictly increasing concentrations). The optional washout starts at the given sweep. Time 0 = start of the first application.

**Steady state**: each phase is summarized over its last minutes (5 by default): baseline just before the first application, each concentration just before the next one (or the washout, or the end), the washout at the end of the recording. Effects are expressed as % of baseline; the holding current (Ihold) as an absolute change (pA), since an agonist can evoke a current.

**Measurements**: as on the plasticity pages (amplitude, charge, PPR, Rs/Rm/Ihold from the test pulse in whole cell; charge, amplitude, 20–80% slope in a fixed window and fibre volley for fEPSPs, with optional subtraction of a CNQX reference). Windows are placed around the stimulus artifact detected on the baseline.

**Stimulation**: sweeps without a stimulus artifact are excluded and reported.

**Dose-response**: effect (% baseline) = 100 + (Emax − 100) · cⁿ / (cⁿ + EC50ⁿ), least-squares fit on at least 3 concentrations. For an inhibition, Emax < 100% and the EC50 is the IC50. With cumulative doses, desensitization or response drift is confounded with the effect of high doses: a stable baseline and a time-matched control without drug are recommended.

**Statistics**: the summary (one row per cell or slice) loads into the Statistics page; for a population curve, use each cell's “Effect per phase / concentration” table.
"""))

    for f in figures.values():
        plt.close(f)
