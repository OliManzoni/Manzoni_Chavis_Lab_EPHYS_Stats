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
