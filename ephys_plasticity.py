"""Whole-cell (voltage-clamp) evoked EPSC plasticity: per-sweep measurements and summaries.

Pure numerical functions, independent of Streamlit, so they can be tested and reused.

Conventions
-----------
* Currents in pA, time in seconds, command in mV, resistances in MΩ, charge in pC.
* EPSC amplitude and charge are reported as positive numbers whatever the polarity.
* The time axis follows the fEPSP page: 0 is the start of induction, baseline sweeps are at
  t ≤ 0 and post-induction sweeps start after the induction duration.
"""
import numpy as np
import pandas as pd

TEST_PULSE_MAX_MV = 20.0


def detect_test_pulse(t, command, max_step_mv=TEST_PULSE_MAX_MV):
    """First small voltage step of the command waveform: (start_s, end_s, dv_mV) or None."""
    command = np.asarray(command, dtype=float)
    if command.size < 3:
        return None
    holding = command[0]
    deviation = command - holding
    changed = np.abs(deviation) > 0.1
    if not changed.any():
        return None
    first = int(np.flatnonzero(changed)[0])
    level = deviation[first]
    if abs(level) > max_step_mv:
        return None
    same = np.abs(deviation[first:] - level) <= max(0.1, 0.02 * abs(level))
    run = int(np.argmin(same)) if not same.all() else same.size
    last = first + run
    return float(t[first]), float(t[last - 1] + (t[1] - t[0])), float(level)


def _window(t, start, end):
    mask = (t >= start) & (t <= end)
    if mask.sum() < 1:
        raise ValueError(f'Fenêtre {start:.4f}–{end:.4f} s vide pour ce sweep.')
    return mask


def measure_test_pulse(t, current, start, end, dv_mv, transient_ms=2.0, steady_fraction=0.3):
    """Holding current, series (access) resistance, total and membrane resistance.

    Rs = ΔV / ΔI at the peak of the capacitive transient (first ``transient_ms`` of the step);
    Rt = ΔV / ΔI at steady state (last ``steady_fraction`` of the step); Rm = Rt − Rs.
    The baseline current is the mean over the 5 ms preceding the step.
    """
    if not np.isfinite(dv_mv) or dv_mv == 0:
        return dict(Ihold_pA=np.nan, Rs_MOhm=np.nan, Rt_MOhm=np.nan, Rm_MOhm=np.nan)
    pre = (t >= start - 0.005) & (t < start)
    if pre.sum() < 2:
        raise ValueError('Le test pulse doit être précédé d’au moins 5 ms de ligne de base.')
    i_base = float(np.mean(current[pre]))
    early = _window(t, start, start + transient_ms / 1000.0)
    sign = np.sign(dv_mv)
    i_peak = float(current[early][np.argmax(sign * current[early])])
    duration = end - start
    steady = _window(t, end - steady_fraction * duration, end - 1e-9)
    i_ss = float(np.mean(current[steady]))
    d_peak, d_ss = i_peak - i_base, i_ss - i_base
    rs = dv_mv / d_peak * 1000.0 if sign * d_peak > 0 else np.nan
    rt = dv_mv / d_ss * 1000.0 if sign * d_ss > 0 else np.nan
    return dict(Ihold_pA=i_base, Rs_MOhm=rs, Rt_MOhm=rt, Rm_MOhm=rt - rs if np.isfinite(rt) and np.isfinite(rs) else np.nan)


def measure_epsc(t, current, zero_win, peak_win, *, inward=True, peak_avg_ms=0.2):
    """EPSC amplitude (pA, positive), charge (pC, positive) and peak latency (ms).

    The trace is referenced to the mean of ``zero_win``. The extremum within ``peak_win`` is
    averaged over ± ``peak_avg_ms`` to reduce the bias of a single noisy sample.
    """
    zero = _window(t, *zero_win)
    signal = (current - np.mean(current[zero])) * (-1.0 if inward else 1.0)
    peak = _window(t, *peak_win)
    idx = np.flatnonzero(peak)
    k = idx[int(np.argmax(signal[idx]))]
    half = max(0, int(round(peak_avg_ms / 1000.0 / (t[1] - t[0]))))
    amp = float(np.mean(signal[max(idx[0], k - half):min(idx[-1], k + half) + 1]))
    charge = float(np.trapezoid(signal[idx], x=t[idx])) if hasattr(np, 'trapezoid') else float(np.trapz(signal[idx], x=t[idx]))
    return amp, charge, float((t[k] - peak_win[0]) * 1000.0)


def measure_sweep(t, current, command, *, zero_win, peak_win, inward=True, peak_avg_ms=0.2,
                  ppr_win=None, test_pulse=None):
    """All measurements of one sweep. ``test_pulse`` = (start_s, end_s, dv_mV or None)."""
    amp, charge, latency = measure_epsc(t, current, zero_win, peak_win, inward=inward, peak_avg_ms=peak_avg_ms)
    row = dict(Amp_raw=amp, Charge_raw=charge, Latency_ms=latency)
    if ppr_win is not None:
        amp2, _, _ = measure_epsc(t, current, zero_win, ppr_win, inward=inward, peak_avg_ms=peak_avg_ms)
        row.update(Amp2_raw=amp2, PPR=amp2 / amp if amp > 0 else np.nan)
    if test_pulse is not None:
        start, end, dv = test_pulse
        if dv is None:
            if command is None:
                raise ValueError('Amplitude du test pulse inconnue : indiquez-la ou utilisez un fichier contenant la commande.')
            before = (t >= start - 0.005) & (t < start)
            during = (t >= start) & (t < end)
            dv = float(np.mean(command[during]) - np.mean(command[before]))
        row.update(measure_test_pulse(t, current, start, end, dv))
        row['TestPulse_mV'] = dv
    else:
        row['Ihold_pA'] = float(np.mean(current[_window(t, *zero_win)]))
    return row


def build_time_course(base_rows, post_rows, sweep_interval_s, induction_min):
    """Long table of sweeps with the fEPSP time convention (0 = induction onset)."""
    dt_min = sweep_interval_s / 60.0
    base = pd.DataFrame(base_rows)
    post = pd.DataFrame(post_rows)
    base.insert(0, 'Phase', 'baseline')
    post.insert(0, 'Phase', 'post')
    base.insert(1, 'Time_min', np.arange(-len(base) + 1, 1) * dt_min)
    post.insert(1, 'Time_min', induction_min + np.arange(1, len(post) + 1) * dt_min)
    return pd.concat([base, post], ignore_index=True)


def normalize_and_flag(df, norm_window, *, rs_tolerance_pct=20.0, exclude_flagged=False):
    """Add normalized columns and access-resistance QC flags.

    Rs reference = mean Rs over the normalization window. A sweep is flagged when its Rs
    departs from that reference by more than ``rs_tolerance_pct``. With ``exclude_flagged``,
    flagged sweeps are left out of the normalization reference and of the binned curves
    (they stay in the export with ``Included = False``).
    """
    out = df.copy()
    ref_mask = out.Time_min.between(*norm_window)
    if 'Rs_MOhm' in out and out.loc[ref_mask, 'Rs_MOhm'].notna().any():
        rs_ref = out.loc[ref_mask, 'Rs_MOhm'].mean()
        out['Rs_change_pct'] = (out.Rs_MOhm / rs_ref - 1) * 100
        out['Rs_flag'] = out.Rs_change_pct.abs() > rs_tolerance_pct
    else:
        out['Rs_change_pct'] = np.nan
        out['Rs_flag'] = False
    out['Included'] = ~out.Rs_flag if exclude_flagged else True
    use = ref_mask & out.Included
    ref_amp, ref_ch = out.loc[use, 'Amp_raw'].mean(), out.loc[use, 'Charge_raw'].mean()
    if not (np.isfinite(ref_amp) and np.isfinite(ref_ch)) or ref_amp <= 0 or ref_ch <= 0:
        raise ValueError('La fenêtre de normalisation ne contient pas de référence exploitable '
                         '(EPSC absent, de polarité inverse, ou sweeps tous exclus).')
    out['Amp_norm'] = out.Amp_raw / ref_amp * 100
    out['Charge_norm'] = out.Charge_raw / ref_ch * 100
    return out, dict(ref_amp_pA=ref_amp, ref_charge_pC=ref_ch)


def bin_time_course(df, bin_min):
    d = df.loc[df.Included].copy()
    d['Bin_id'] = np.floor(d.Time_min / bin_min)
    agg = dict(Time_avg=('Time_min', 'mean'), Amp_m=('Amp_norm', 'mean'), Amp_sem=('Amp_norm', 'sem'),
               Amp_sd=('Amp_norm', 'std'), Ch_m=('Charge_norm', 'mean'), Ch_sem=('Charge_norm', 'sem'),
               Ch_sd=('Charge_norm', 'std'), N_sweeps=('Amp_norm', 'count'))
    for column in ('PPR', 'Rs_MOhm', 'Ihold_pA'):
        if column in d:
            agg[column + '_m'] = (column, 'mean')
    return d.groupby('Bin_id').agg(**agg).reset_index()


def cell_summary(df, norm_window, late_window, refs, *, rs_tolerance_pct=20.0):
    """One row per cell for the Statistics page."""
    base = df.loc[df.Time_min.between(*norm_window) & df.Included]
    late = df.loc[df.Time_min.between(*late_window) & df.Included]
    row = dict(Baseline_Amp_pA=refs['ref_amp_pA'], Baseline_Charge_pC=refs['ref_charge_pC'],
               Late_Amp_pct=late.Amp_norm.mean(), Late_Charge_pct=late.Charge_norm.mean(),
               N_sweeps_baseline=len(base), N_sweeps_late=len(late),
               Late_window_min=f'{late_window[0]:g}–{late_window[1]:g}')
    for column in ('PPR', 'Rs_MOhm', 'Rm_MOhm', 'Ihold_pA'):
        if column in df:
            row[f'Baseline_{column}'] = base[column].mean()
            row[f'Late_{column}'] = late[column].mean()
    if 'Rs_MOhm' in df and np.isfinite(row.get('Baseline_Rs_MOhm', np.nan)):
        change = (row['Late_Rs_MOhm'] / row['Baseline_Rs_MOhm'] - 1) * 100
        row['Rs_change_late_pct'] = change
        row['Rs_stable'] = bool(abs(change) <= rs_tolerance_pct)
    return row


# --- Field potentials (fEPSP) -------------------------------------------------------------

def _trapezoid(y, x):
    return float(np.trapezoid(y, x=x)) if hasattr(np, 'trapezoid') else float(np.trapz(y, x=x))


def fepsp_slope(t, signal, peak_idx, low=0.2, high=0.8):
    """Slope (mV/ms) of the rising phase between ``low`` and ``high`` of the peak.

    ``signal`` is polarity-corrected (the response is positive). The search starts at the
    peak and walks backwards while the signal stays above the low level, so a fibre volley
    or a stimulus artifact that returns to baseline before the response does not enter the fit. With three or more
    samples between the two levels, the slope is the least-squares regression on those
    samples; otherwise the two interpolated crossing times are used.
    """
    amp = signal[peak_idx]
    if not np.isfinite(amp) or amp <= 0 or peak_idx < 2:
        return np.nan
    lo, hi = low * amp, high * amp
    i = peak_idx
    while i > 0 and signal[i - 1] > lo:
        i -= 1
    start = i - 1  # last sample at or below the low level before the peak
    if start < 0:
        return np.nan
    seg_t, seg_y = t[start:peak_idx + 1], signal[start:peak_idx + 1]
    inside = (seg_y >= lo) & (seg_y <= hi)
    if inside.sum() >= 3:
        # least-squares slope on every sample of the rising phase between the two levels
        slope = np.polyfit(seg_t[inside] * 1000.0, seg_y[inside], 1)[0]
    else:
        # few samples (low sampling rate or very fast rise): interpolated crossing times
        rising = np.maximum.accumulate(seg_y)
        t_lo = np.interp(lo, rising, seg_t * 1000.0)
        t_hi = np.interp(hi, rising, seg_t * 1000.0)
        slope = (hi - lo) / (t_hi - t_lo) if t_hi > t_lo else np.nan
    return float(slope)


def slope_window(t, signal, peak_win, low=0.2, high=0.8):
    """Times (s) where the rising phase crosses ``low`` and ``high`` of the peak.

    Applied to the mean baseline response (polarity-corrected), it fixes once the window in
    which every sweep's slope is then fitted, as with fixed cursors in Clampfit or WinLTP.
    Returns None when no rising phase is found.
    """
    idx = np.flatnonzero(_window(t, *peak_win))
    k = idx[int(np.argmax(signal[idx]))]
    amp = signal[k]
    if not np.isfinite(amp) or amp <= 0:
        return None
    i = k
    while i > 0 and signal[i - 1] > low * amp:
        i -= 1
    j = i
    while j < k and signal[j] < high * amp:
        j += 1
    if j - i < 1:
        return None
    return float(t[i]), float(t[j])


def fepsp_measure(t, response, zero_win, peak_win, *, negative=True, slope_range=(0.2, 0.8),
                  raw=None, fv_win=None, slope_win=None):
    """fEPSP amplitude, area (mV·s), 20–80 % slope (mV/ms) and optional fibre-volley amplitude.

    ``response`` is the trace used for the synaptic measures (CNQX-subtracted on the fEPSP
    page). Values are positive whatever the polarity. The fibre volley, removed by the CNQX
    subtraction, is measured on ``raw`` (the unsubtracted sweep) as its extremum in
    ``fv_win`` relative to the zero window.
    """
    zero = _window(t, *zero_win)
    sign = -1.0 if negative else 1.0
    signal = sign * (response - np.mean(response[zero]))
    idx = np.flatnonzero(_window(t, *peak_win))
    k = idx[int(np.argmax(signal[idx]))]
    if slope_win is not None:
        in_win = (t >= slope_win[0]) & (t <= slope_win[1])
        slope = float(np.polyfit(t[in_win] * 1000.0, signal[in_win], 1)[0]) if in_win.sum() >= 2 else np.nan
    else:
        slope = fepsp_slope(t, signal, k, *slope_range)
    out = dict(Amp_raw=float(signal[k]), Charge_raw=_trapezoid(signal[idx], t[idx]),
               Slope_raw=slope,
               Peak_latency_ms=float((t[k] - peak_win[0]) * 1000.0))
    if fv_win is not None:
        source = response if raw is None else raw
        raw_signal = sign * (source - np.mean(source[zero]))
        out['FV_raw'] = float(np.max(raw_signal[_window(t, *fv_win)]))
    return out


def normalize_columns(df, norm_window, columns):
    """Add ``<name>_norm`` (% of the mean over ``norm_window``) for each ``<name>_raw`` column."""
    out = df.copy()
    ref = out.Time_min.between(*norm_window)
    if 'Included' in out:
        ref &= out.Included
    refs = {}
    for name in columns:
        value = out.loc[ref, f'{name}_raw'].mean()
        if not np.isfinite(value) or value <= 0:
            raise ValueError(f'Référence nulle ou absente pour « {name} » dans la fenêtre de normalisation.')
        out[f'{name}_norm'] = out[f'{name}_raw'] / value * 100
        refs[name] = float(value)
    return out, refs


def bin_columns(df, bin_min, columns):
    d = df.loc[df['Included']] if 'Included' in df else df
    d = d.assign(Bin_id=np.floor(d.Time_min / bin_min))
    agg = dict(Time_avg=('Time_min', 'mean'), N_sweeps=('Time_min', 'count'))
    for name in columns:
        agg[f'{name}_m'] = (f'{name}_norm', 'mean')
        agg[f'{name}_sem'] = (f'{name}_norm', 'sem')
        agg[f'{name}_sd'] = (f'{name}_norm', 'std')
    return d.groupby('Bin_id').agg(**agg).reset_index()


def analyze_fepsp_pair(t, base_sweeps, post_sweeps, cnqx_idx, *, zero_win, peak_win, negative=True,
                       slope_range=(0.2, 0.8), fv_win=None, sweep_interval_s=10., induction_min=10.,
                       post_idx=None, base_idx=None):
    """Whole fEPSP experiment: CNQX template subtraction, per-sweep measures, time axis.

    ``cnqx_idx`` are the post-file sweeps averaged as CNQX template; ``post_idx`` the post
    sweeps measured (default: every sweep before the first CNQX sweep); ``base_idx`` the
    baseline sweeps measured (default: all).

    The 20–80 % slope window is located once on the mean baseline response, then the slope
    of every sweep is fitted in that fixed window (``course.attrs['slope_window_s']``). On
    small or noisy field potentials this is far more stable than locating the 20 and 80 %
    levels sweep by sweep.
    """
    n = min(len(t), min(len(s) for s in list(base_sweeps) + list(post_sweeps)))
    t = np.asarray(t[:n], float)
    cnqx = np.mean([post_sweeps[i][:n] for i in cnqx_idx], axis=0)
    if post_idx is None:
        post_idx = range(0, min(cnqx_idx))
    if base_idx is None:
        base_idx = range(len(base_sweeps))
    sign = -1.0 if negative else 1.0
    zero = _window(t, *zero_win)
    mean_base = np.mean([sign * (np.asarray(base_sweeps[i][:n], float) - cnqx) for i in base_idx], axis=0)
    mean_base = mean_base - mean_base[zero].mean()
    s_win = slope_window(t, mean_base, peak_win, *slope_range)
    def rows(sweeps, indices):
        out = []
        for i in indices:
            raw = np.asarray(sweeps[i][:n], float)
            out.append(dict(Sweep=int(i), **fepsp_measure(t, raw - cnqx, zero_win, peak_win, negative=negative,
                                                          slope_range=slope_range, raw=raw, fv_win=fv_win,
                                                          slope_win=s_win)))
        return out
    course = build_time_course(rows(base_sweeps, base_idx), rows(post_sweeps, post_idx),
                               sweep_interval_s, induction_min)
    course.attrs['slope_window_s'] = s_win
    return course, cnqx


def summarize_fepsp(df, measures, norm_window, late_window, refs):
    """One row per fEPSP recording: baseline reference (raw units) and late value (% baseline)."""
    late = df.loc[df.Time_min.between(*late_window)]
    row = dict(N_sweeps_baseline=int(df.Time_min.between(*norm_window).sum()), N_sweeps_late=len(late),
               Late_window_min=f'{late_window[0]:g}–{late_window[1]:g}')
    units = dict(Amp='mV', Charge='mV_s', Slope='mV_per_ms', FV='mV')
    for name in measures:
        row[f'Baseline_{name}_{units.get(name, "raw")}'] = refs[name]
        row[f'Late_{name}_pct'] = late[f'{name}_norm'].mean()
    return row


# --- Population time courses --------------------------------------------------------------

def population_time_course(df, measure, bin_min, unit='Animal_ID'):
    """Mean normalized time course across cells or animals.

    Sweeps are first averaged within each cell and time bin, then cells within each animal
    (when ``unit`` is ``'Animal_ID'``), so every independent unit weighs the same whatever
    its number of sweeps or cells. Returns (units table, summary table).
    """
    column = f'{measure}_norm'
    d = df.copy()
    if 'Included' in d:
        d = d.loc[d.Included.astype(str).str.lower().isin(['true', '1'])]
    d = d.loc[d[column].notna()]
    d['Bin_id'] = np.floor(d.Time_min / bin_min).astype(int)
    keys = ['Condition', 'Animal_ID', 'Cell_ID', 'Bin_id']
    cells = d.groupby(keys, as_index=False, dropna=False)[column].mean()
    if unit == 'Animal_ID':
        units = cells.groupby(['Condition', 'Animal_ID', 'Bin_id'], as_index=False, dropna=False)[column].mean()
    else:
        units = cells.assign(Unit=cells.Animal_ID.fillna('').astype(str) + ' / ' + cells.Cell_ID.astype(str))
    units['Time_min'] = (units.Bin_id + 0.5) * bin_min
    summary = units.groupby(['Condition', 'Bin_id'], as_index=False).agg(
        Time_min=('Time_min', 'first'), N=(column, 'count'), Mean=(column, 'mean'),
        SEM=(column, 'sem'), SD=(column, 'std'))
    from scipy import stats
    summary['CI95_halfwidth'] = stats.t.ppf(.975, summary.N - 1) * summary.SEM
    return units, summary


def detect_cnqx_washin(t, post_sweeps, zero_win, peak_win, *, negative=True, n_template=5, fraction=0.5):
    """Index of the first post sweep affected by the CNQX wash-in, or None.

    The last ``n_template`` sweeps serve as the blocked reference. The synaptic charge of
    each post sweep (after subtracting that reference) is smoothed with a 5-sweep running
    median; the wash-in starts after the last sweep whose charge is still at least
    ``fraction`` of the median charge of the first 60 % of the post recording. A few
    sweeps before that point should be left out of the analysis as a safety margin.
    """
    n = min(len(t), min(len(s) for s in post_sweeps))
    t = np.asarray(t[:n], float)
    if len(post_sweeps) < n_template + 10:
        return None
    template = np.mean([s[:n] for s in post_sweeps[-n_template:]], axis=0)
    zero, idx = _window(t, *zero_win), np.flatnonzero(_window(t, *peak_win))
    sign = -1.0 if negative else 1.0
    charges = []
    for s in post_sweeps:
        y = sign * (np.asarray(s[:n], float) - template)
        y = y - y[zero].mean()
        charges.append(_trapezoid(y[idx], t[idx]))
    smooth = pd.Series(charges).rolling(5, center=True, min_periods=1).median().to_numpy()
    reference = np.median(smooth[:max(5, int(.6 * len(smooth)))])
    if not np.isfinite(reference) or reference <= 0:
        return None
    above = np.flatnonzero(smooth >= fraction * reference)
    if above.size == 0:
        return None
    onset = int(above[-1]) + 1
    return onset if onset < len(post_sweeps) - n_template else None


def induction_from_timestamps(abf_base, abf_post, sweep_interval_s):
    """Induction duration (min) implied by the files' start times, or None if implausible.

    With the time convention of these pages (last baseline sweep at 0, first post sweep at
    induction + one interval), this is the gap between the last baseline sweep and the
    first post sweep, minus one interval.
    """
    try:
        start_b = abf_base.abfDateTime.timestamp()
        start_p = abf_post.abfDateTime.timestamp()
        interval_b = float(getattr(abf_base, 'sweepIntervalSec', 0) or sweep_interval_s)
    except (AttributeError, TypeError, ValueError, OSError):
        return None
    gap_min = (start_p - (start_b + (abf_base.sweepCount - 1) * interval_b)) / 60.0 - sweep_interval_s / 60.0
    return float(gap_min) if 0 <= gap_min <= 180 else None


# --- Recording checks for real-world files -----------------------------------------------

def command_likeness(signal, command):
    """Median |signal − command|: near 0 when a channel records the clamp potential itself.

    Clampex channel names and units are sometimes mislabeled (e.g. the current channel called
    "Vm_Scaled" in mV). A channel that follows the command to within a few mV is the voltage
    monitor; the current channel departs from it by tens of units.
    """
    signal, command = np.asarray(signal, float), np.asarray(command, float)
    n = min(signal.size, command.size)
    return float(np.median(np.abs(signal[:n] - command[:n]))) if n else np.inf


def guess_current_channel(channels, command, tolerance=5.0):
    """Index of the channel that does not follow the command (the current), or None if ambiguous.

    channels: list of 1-D arrays (one sweep per channel). Returns None when no channel, or more than
    one channel, departs from the command by more than ``tolerance``.
    """
    if command is None:
        return None
    scores = [command_likeness(c, command) for c in channels]
    candidates = [i for i, s in enumerate(scores) if s > tolerance]
    return candidates[0] if len(candidates) == 1 else None


def _robust_sd(x):
    x = np.asarray(x, float)
    mad = np.median(np.abs(x - np.median(x)))
    return 1.4826 * mad if mad > 0 else (np.std(x) or 1e-12)


def detect_stimuli(t, trace, exclude=(), z=40.0, min_separation_s=0.005, max_count=4):
    """Times (s) of stimulus artifacts in a (mean) sweep: very fast current transients.

    The first derivative is compared with its robust spread; samples above ``z`` robust SDs,
    outside the ``exclude`` intervals (e.g. test-pulse edges), are grouped and the onset of each
    group is returned, earliest first. When the command is unknown, the two edges of a voltage
    step are recognized and dropped: they have opposite directions and shift the holding current
    by opposite, nearly equal amounts, whereas stimulus artifacts share one direction.
    """
    t, trace = np.asarray(t, float), np.asarray(trace, float)
    if t.size < 10:
        return []
    d = np.diff(trace)
    score = (np.abs(d) - np.median(np.abs(d))) / _robust_sd(np.abs(d))
    hits = np.flatnonzero(score > z)
    groups = []
    for idx in hits:
        x = t[idx]
        if any(a <= x <= b for a, b in exclude):
            continue
        if groups and x - t[groups[-1][-1]] < min_separation_s:
            groups[-1].append(idx)
            continue
        groups.append([idx])
    dt = t[1] - t[0]

    def level(i0, a_ms, b_ms):
        a, b = i0 + int(a_ms / 1000 / dt), i0 + int(b_ms / 1000 / dt)
        a, b = max(0, min(a, trace.size - 1)), max(0, min(b, trace.size))
        return trace[a:b].mean() if b > a else np.nan

    info = []
    for g in groups:
        i0 = g[0]
        sign = np.sign(d[g[np.argmax(np.abs(d[g]))]])
        shift = level(i0, 15, 25) - level(i0, -5, -0.5)
        info.append((t[i0], sign, shift))
    keep = [True] * len(info)
    for k in range(len(info) - 1):
        (_, s1, l1), (_, s2, l2) = info[k], info[k + 1]
        big = max(abs(l1), abs(l2))
        if s1 != s2 and np.isfinite(big) and big > 0 and l1 * l2 < 0 and abs(l1 + l2) < 0.3 * big:
            keep[k] = keep[k + 1] = False
    return [float(x) for (x, _, _), ok in zip(info, keep) if ok][:max_count]


def stimulus_present(t, current, stim_time, zero_win, ratio=8.0, half_width_s=0.001):
    """True if the sweep shows the stimulus artifact at ``stim_time`` (fast transient above noise)."""
    t, current = np.asarray(t, float), np.asarray(current, float)
    near = (t >= stim_time - half_width_s) & (t <= stim_time + 2 * half_width_s)
    quiet = (t >= zero_win[0]) & (t <= zero_win[1])
    if near.sum() < 2 or quiet.sum() < 3:
        return True
    d_near = np.abs(np.diff(current[near])).max()
    noise = _robust_sd(np.diff(current[quiet]))
    return bool(d_near > ratio * max(noise, 1e-12))


def stimulation_end(present, run=6):
    """Index of the last stimulated sweep before ``run`` consecutive unstimulated sweeps, or None.

    Returns None when stimulation never stops for ``run`` sweeps in a row.
    """
    present = list(present)
    for i in range(len(present) - run + 1):
        if not any(present[i:i + run]):
            return i - 1
    return None


def default_windows(stimuli, sweep_length, zero_ms=8.0, artifact_ms=1.5, epsc_ms=25.0):
    """Zero, peak and (if two stimuli) second-peak windows placed around detected stimuli."""
    if not stimuli:
        return None
    s1 = stimuli[0]
    zero = (max(0.0, s1 - (zero_ms + 0.5) / 1000), max(0.0, s1 - 0.0005))
    peak_end = s1 + epsc_ms / 1000
    second = None
    if len(stimuli) > 1:
        s2 = stimuli[1]
        peak_end = min(peak_end, s2 - 0.0005)
        second = (s2 + artifact_ms / 1000, min(sweep_length, s2 + epsc_ms / 1000))
    peak = (s1 + artifact_ms / 1000, min(sweep_length, peak_end))
    return dict(zero=zero, peak=peak, peak2=second)


def detect_stimuli_in_sweeps(t, sweeps, exclude=(), fraction=0.6, max_check=12):
    """Stimulus artifacts found on the mean of ``sweeps`` and confirmed on individual sweeps.

    Averaging removes noise, so on the mean trace a fast synaptic onset can pass for an
    artifact; a real artifact stands out of the noise in single sweeps too. A candidate is kept
    when it is present in at least ``fraction`` of up to ``max_check`` sweeps.
    """
    sweeps = [np.asarray(s, float) for s in sweeps]
    if not sweeps:
        return []
    n = min(len(t), min(len(s) for s in sweeps))
    t = np.asarray(t, float)[:n]
    mean = np.mean([s[:n] for s in sweeps], axis=0)
    picks = np.linspace(0, len(sweeps) - 1, min(max_check, len(sweeps))).astype(int)
    kept = []
    for s0 in detect_stimuli(t, mean, exclude=exclude):
        quiet = (max(0.0, s0 - 0.009), max(0.0, s0 - 0.001))
        if quiet[1] - quiet[0] < 0.003:
            continue
        hits = sum(stimulus_present(t, sweeps[i][:n], s0, quiet) for i in picks)
        if hits >= fraction * len(picks):
            kept.append(s0)
    return kept
