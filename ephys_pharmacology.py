"""Pharmacology of evoked responses: one application or cumulative increasing doses.

Pure numerical functions, independent of Streamlit.

A recording is one or several ABF files played in order. Sweeps are numbered globally
(0 … N−1 across files) and timed from the files' start times, so the gaps between files
are real time. The protocol is a list of steps ``[(start_sweep, concentration), …]`` in
increasing order of sweeps, plus an optional washout start sweep. One step = a single
application; several steps = cumulative concentrations.

Time 0 is the start of the first application. Each phase is summarized over its last
``window_min`` minutes (steady state): the baseline just before the first application,
each concentration just before the next one (or the washout, or the end of recording),
and the washout at the end of the recording.
"""
import numpy as np
import pandas as pd

UNIT_FACTORS = {'pM': 1e-12, 'nM': 1e-9, 'µM': 1e-6, 'mM': 1e-3, 'M': 1.0}


def sweep_table(files):
    """Global sweep table for files given as ``[(abf, name), …]`` (any order: sorted by start time).

    Columns: Global, File, Sweep, Time_abs_min (from the start of the first file).
    """
    def start(abf):
        try:
            return abf.abfDateTime.timestamp()
        except (AttributeError, OSError, ValueError):
            return None
    starts = [start(a) for a, _ in files]
    order = sorted(range(len(files)), key=lambda i: (starts[i] is None, starts[i] or 0, i))
    rows, clock = [], 0.0
    t0 = starts[order[0]] if starts[order[0]] is not None else None
    for i in order:
        abf, name = files[i]
        interval = float(getattr(abf, 'sweepIntervalSec', 0) or 0) or float(abf.sweepLengthSec)
        if t0 is not None and starts[i] is not None:
            clock = (starts[i] - t0) / 60.0
        for s in range(abf.sweepCount):
            rows.append(dict(File=name, FileIndex=i, Sweep=s, Time_abs_min=clock + s * interval / 60.0))
        clock = rows[-1]['Time_abs_min'] + interval / 60.0
    table = pd.DataFrame(rows)
    table.insert(0, 'Global', np.arange(len(table)))
    return table


def validate_protocol(steps, washout, n_sweeps):
    """Error message (str) or None. ``steps`` = [(start_sweep, concentration), …]."""
    if not steps:
        return 'Aucune application définie. / No application defined.'
    starts = [int(s) for s, _ in steps]
    if any(s <= 0 or s >= n_sweeps for s in starts):
        return 'Chaque application doit commencer après le 1er sweep et avant le dernier. / Each application must start after the first sweep and before the last.'
    if any(b <= a for a, b in zip(starts, starts[1:])):
        return 'Les applications doivent être dans l’ordre des sweeps. / Applications must follow the sweep order.'
    concs = [float(c) for _, c in steps]
    if any(not np.isfinite(c) or c <= 0 for c in concs):
        return 'Concentrations positives requises. / Positive concentrations required.'
    if len(concs) > 1 and any(b <= a for a, b in zip(concs, concs[1:])):
        return 'Doses cumulées : concentrations strictement croissantes. / Cumulative doses: strictly increasing concentrations.'
    if washout is not None and not (starts[-1] < int(washout) < n_sweeps):
        return 'Le lavage doit commencer après la dernière application. / Washout must start after the last application.'
    return None


def assign_phases(table, steps, washout=None):
    """Add Phase, Concentration and Time_min (0 = start of the first application)."""
    out = table.copy()
    starts = [int(s) for s, _ in steps]
    out['Phase'] = 'baseline'
    out['Concentration'] = 0.0
    for k, (s, c) in enumerate(steps):
        stop = starts[k + 1] if k + 1 < len(starts) else (int(washout) if washout is not None else len(out))
        sel = (out.Global >= s) & (out.Global < stop)
        out.loc[sel, 'Phase'] = f'dose {k + 1}'
        out.loc[sel, 'Concentration'] = float(c)
    if washout is not None:
        out.loc[out.Global >= int(washout), 'Phase'] = 'washout'
    t_app = out.loc[out.Global == starts[0], 'Time_abs_min'].iloc[0]
    out['Time_min'] = out.Time_abs_min - t_app
    return out


def phase_windows(df, window_min):
    """Steady-state window (Time_min start, end) of each phase: its last ``window_min`` minutes.

    Returns an ordered dict-like list of (phase, concentration, start, end, n_sweeps).
    """
    windows = []
    for phase, grp in df.groupby('Phase', sort=False):
        end = grp.Time_min.max()
        start = max(grp.Time_min.min(), end - window_min + 1e-6)  # last window_min of data: 18 sweeps for 3 min at 10 s
        n = int(grp.Time_min.between(start, end).sum())
        windows.append((phase, float(grp.Concentration.iloc[0]), float(start), float(end), n))
    order = {'baseline': -1, 'washout': 10 ** 6}
    return sorted(windows, key=lambda w: order[w[0]] if w[0] in order else int(w[0].split()[-1]))


def summarize_phases(df, measures, windows, *, absolute=(), included='Included'):
    """One row per phase: mean of each measure, % of baseline (or change, for ``absolute`` measures)."""
    use = df[df[included]] if included in df else df
    rows = []
    for phase, conc, start, end, _ in windows:
        sel = use[(use.Phase == phase) & use.Time_min.between(start, end)]
        row = dict(Phase=phase, Concentration=conc, Window_min=f'{start:.2f}–{end:.2f}', N_sweeps=len(sel))
        for m in measures:
            row[m] = float(sel[m].mean()) if len(sel) else np.nan
        rows.append(row)
    table = pd.DataFrame(rows)
    base = table[table.Phase == 'baseline'].iloc[0]
    for m in measures:
        if m in absolute:
            table[f'{m}_change'] = table[m] - base[m]
        else:
            table[f'{m}_pct'] = 100.0 * table[m] / base[m] if np.isfinite(base[m]) and base[m] != 0 else np.nan
    return table


def normalize_to_baseline(df, measures, baseline_window):
    """Add ``<measure>_norm`` (% of the mean over ``baseline_window`` in Time_min)."""
    out = df.copy()
    sel = out.Time_min.between(*baseline_window)
    if 'Included' in out:
        sel &= out.Included
    for m in measures:
        ref = out.loc[sel, m].mean()
        out[f'{m}_norm'] = 100.0 * out[m] / ref if np.isfinite(ref) and ref != 0 else np.nan
    return out


def hill(conc, ec50, n_hill, emax, baseline=100.0):
    """Effect (% of baseline) = baseline + (emax − baseline) · cⁿ / (cⁿ + EC50ⁿ)."""
    c = np.asarray(conc, float)
    return baseline + (emax - baseline) * c ** n_hill / (c ** n_hill + ec50 ** n_hill)


def fit_hill(concentrations, effects_pct):
    """Fit the Hill equation to effect (% baseline) vs concentration. Needs ≥ 3 concentrations.

    Returns dict(EC50, Hill, Emax_pct, R2) or None. Concentrations are fitted in log space
    (EC50 as 10^logEC50) so that the search is well scaled whatever the unit. For an inhibition,
    Emax < 100 and the EC50 is the IC50.
    """
    from scipy.optimize import curve_fit
    c = np.asarray(concentrations, float)
    y = np.asarray(effects_pct, float)
    ok = np.isfinite(c) & np.isfinite(y) & (c > 0)
    c, y = c[ok], y[ok]
    if c.size < 3:
        return None
    model = lambda x, log_ec50, n, emax: hill(x, 10 ** log_ec50, n, emax)
    emax0 = y[-1]
    p0 = [np.log10(np.median(c)), 1.0, emax0]
    lo = [np.log10(c.min()) - 3, 0.2, -1000.0]
    hi = [np.log10(c.max()) + 3, 5.0, 1000.0]
    try:
        p, _ = curve_fit(model, c, y, p0=p0, bounds=(lo, hi), maxfev=20000)
    except (RuntimeError, ValueError):
        return None
    pred = model(c, *p)
    ss_res = float(np.sum((y - pred) ** 2))
    ss_tot = float(np.sum((y - y.mean()) ** 2))
    return dict(EC50=float(10 ** p[0]), Hill=float(p[1]), Emax_pct=float(p[2]),
                R2=1 - ss_res / ss_tot if ss_tot > 0 else np.nan)


def cell_summary(phases, measures, drug, unit, *, absolute=(), fit=None, fit_measure=None):
    """One row per recording for the Statistics page (wide format)."""
    row = dict(Drug=drug, Concentration_unit=unit)
    base = phases[phases.Phase == 'baseline'].iloc[0]
    for m in measures:
        row[f'Baseline_{m}'] = base[m]
    for _, r in phases[phases.Phase != 'baseline'].iterrows():
        tag = 'Washout' if r.Phase == 'washout' else f"{r.Concentration:g}{unit}"
        for m in measures:
            key = f'{m}_change' if m in absolute else f'{m}_pct'
            row[f'{tag}_{key}'] = r[key]
    if fit:
        row.update({f'Fit_{fit_measure}_{k}': v for k, v in fit.items()})
    return row
