"""Numerical analyses separated from UI; measurement definitions preserved."""
import tempfile
from pathlib import Path
import numpy as np
import pyabf
from scipy.signal import find_peaks
from scipy.ndimage import gaussian_filter1d
from scipy import signal, integrate, ndimage
from scipy.optimize import curve_fit

DEFAULT_STEP_WINDOW_S = (0.1, 0.6)


def read_abf(payload):
    with tempfile.NamedTemporaryFile(suffix='.abf', delete=False) as f:
        path = Path(f.name)
        f.write(payload)
    try:
        abf = pyabf.ABF(str(path))
        abf.setSweep(0)
        return abf
    finally:
        path.unlink(missing_ok=True)


def detect_step_window(abf, tolerance=1e-6):
    """Current-step window (s) read from the command waveform, or None.

    Uses the sweep whose command departs most from its holding value and returns the
    first and last sample where it differs from that holding value.
    """
    best, best_size = None, 0.
    for sweep in abf.sweepList:
        abf.setSweep(sweep)
        command = np.asarray(abf.sweepC, dtype=float)
        if command.size == 0:
            continue
        deviation = np.abs(command - command[0])
        if deviation.max() > max(best_size, tolerance):
            best_size = deviation.max()
            changed = np.flatnonzero(deviation > 0.5 * deviation.max())
            best = (changed[0] / abf.dataRate, (changed[-1] + 1) / abf.dataRate)
    abf.setSweep(0)
    return best


def fit_membrane_tau(trace, idx_start, sr):
    """Mono-exponential membrane time constant (ms) of a hyperpolarizing step.

    Fit from step onset to the voltage minimum (before any sag), V(t) = V∞ + (V0 − V∞)·e^(−t/τ).
    Returns NaN if the segment is too short or the fit fails.
    """
    response = np.asarray(trace[idx_start:], dtype=float)
    if response.size < 10:
        return np.nan
    stop = int(np.argmin(response)) + 1
    segment = response[:stop]
    if segment.size < 10:
        return np.nan
    t_ms = np.arange(segment.size) * 1000.0 / sr
    v0, vmin = float(np.mean(trace[max(0, idx_start - int(sr * .005)):idx_start])), float(segment[-1])
    guess = max(t_ms[-1] / 3, 1000.0 / sr)
    try:
        (v_inf, amplitude, tau), _ = curve_fit(lambda t, a, b, c: a + b * np.exp(-t / c), t_ms, segment,
                                               p0=(vmin, v0 - vmin, guess),
                                               bounds=([-np.inf, -np.inf, 1000.0 / sr], [np.inf, np.inf, 1000.0]),
                                               maxfev=5000)
    except (RuntimeError, ValueError):
        return np.nan
    return float(tau) if np.isfinite(tau) else np.nan


def analyze_spikes(abf, spike_threshold, dvdt_threshold, window_s=DEFAULT_STEP_WINDOW_S, depol_block_mv=-45.0):
    abf.setSweep(0)
    if abf.sweepUnitsY != 'mV' or abf.sweepUnitsC not in ('pA','nA'):
        raise ValueError('L’analyse d’excitabilité attend une tension en mV et une commande en pA ou nA.')
    w_start, w_end = float(window_s[0]), float(window_s[1])
    if not 0 < w_start < w_end:
        raise ValueError('La fenêtre d’injection doit commencer après 0 s et se terminer après son début.')
    if abf.sweepLengthSec < w_end:
        raise ValueError(f'Les sweeps doivent couvrir la fenêtre d’injection ({w_start*1000:.0f}–{w_end*1000:.0f} ms).')
    unit_i, unit_v = abf.sweepUnitsC, abf.sweepUnitsY
    sr = abf.dataRate
    dt_ms = (1.0 / sr) * 1000.0
    idx_start, idx_end = int(round(sr * w_start)), int(round(sr * w_end))

    courants, v_stat, v_peak, v_rest_list, n_spikes = [], [], [], [], []
    v_thresh_list, ap_amps, ap_widths, ap_rise, ap_decay, ap_ahp = [], [], [], [], [], []
    sweep_all_ahps_indices = [] 

    # Listes de suivi pour le bloc de dépolarisation
    excluded_sweeps = []
    is_excluded_list = []
    has_reached_rheobase = False

    for sweep in abf.sweepList:
        abf.setSweep(sweep)
        i_cmd = np.mean(abf.sweepC[idx_start:idx_end])
        v_r = np.mean(abf.sweepY[0:idx_start])
        v_s = np.mean(abf.sweepY[idx_end - int(sr*0.05) : idx_end])
        v_p = np.min(abf.sweepY[idx_start:idx_end]) if i_cmd < 0 else np.max(abf.sweepY[idx_start:idx_end])

        trace_win = abf.sweepY[idx_start:idx_end]

        min_dist_samples = int(sr * 0.003) 
        peaks, _ = find_peaks(trace_win, height=spike_threshold, distance=min_dist_samples)
        num_spikes = len(peaks)

        # --- DÉTECTION INTELLIGENTE DU DEPOLARIZATION BLOCK ---
        is_depol_block = False

        if num_spikes > 0:
            has_reached_rheobase = True # La cellule a prouvé qu'elle pouvait décharger
            if i_cmd > 0 and v_s > depol_block_mv:
                # Arrêt précoce : On demande num_spikes > 1 pour ne pas faussement exclure la rhéobase
                if num_spikes > 1 and peaks[-1] < int((idx_end - idx_start) * 0.6):
                    is_depol_block = True
        else:
            # 0 Spike : Est-ce un Depol Block ou juste avant la rhéobase ?
            if i_cmd > 0 and v_s > depol_block_mv:
                # Ne déclenche le bloc que si on a déjà dépassé la rhéobase lors d'un sweep précédent
                if has_reached_rheobase:
                    is_depol_block = True

        if is_depol_block:
            excluded_sweeps.append(sweep)
        is_excluded_list.append(is_depol_block)

        vt, amp, width, rise, decay, ahp_1st = [np.nan]*6
        ahp_indices_for_current_sweep = []

        if num_spikes > 0:
            pk_idx_1st = peaks[0]
            s_start = max(0, pk_idx_1st - int(sr * 0.015))
            seg = trace_win[s_start:pk_idx_1st]

            if len(seg) > 1:
                smoothed = gaussian_filter1d(seg, sigma=1)
                dvdt = np.diff(smoothed) / dt_ms
                cross = np.where(dvdt > dvdt_threshold)[0]

                if len(cross) > 0:
                    idx_t_seg = cross[0]
                    vt = seg[idx_t_seg]
                    idx_t_glob = s_start + idx_t_seg
                    amp = trace_win[pk_idx_1st] - vt

                    if amp > 0:
                        v50 = vt + 0.5*amp; v10 = vt + 0.1*amp; v90 = vt + 0.9*amp
                        up = trace_win[idx_t_glob:pk_idx_1st]

                        dn_end_1st = peaks[1] if num_spikes > 1 else min(len(trace_win), pk_idx_1st + int(sr * 0.1))
                        dn_1st = trace_win[pk_idx_1st:dn_end_1st]

                        r10 = np.where(up >= v10)[0]; r90 = np.where(up >= v90)[0]
                        if len(r10)>0 and len(r90)>0: rise = (r90[0]-r10[0])*dt_ms

                        d90 = np.where(dn_1st <= v90)[0]; d10 = np.where(dn_1st <= v10)[0]
                        if len(d90)>0 and len(d10)>0: decay = (d10[0]-d90[0])*dt_ms

                        wup = np.where(up >= v50)[0]; wdn = np.where(dn_1st <= v50)[0]
                        if len(wup)>0 and len(wdn)>0: width = ((pk_idx_1st+wdn[0])-(idx_t_glob+wup[0]))*dt_ms

            for i, pk_idx in enumerate(peaks):
                max_search_window = pk_idx + int(sr * 0.05) 

                if i < num_spikes - 1:
                    ahp_end = min(max_search_window, peaks[i+1])
                else:
                    ahp_end = min(max_search_window, len(trace_win))

                dn_segment = trace_win[pk_idx:ahp_end]

                if len(dn_segment) > 0:
                    local_min_idx = np.argmin(dn_segment)
                    global_ahp_idx = idx_start + pk_idx + local_min_idx
                    ahp_indices_for_current_sweep.append(global_ahp_idx)

                    if i == 0:
                        ahp_1st = dn_segment[local_min_idx]

        courants.append(i_cmd); v_stat.append(v_s); v_peak.append(v_p)
        v_rest_list.append(v_r); n_spikes.append(num_spikes); v_thresh_list.append(vt)
        ap_amps.append(amp); ap_widths.append(width); ap_rise.append(rise); ap_decay.append(decay); ap_ahp.append(ahp_1st)
        sweep_all_ahps_indices.append(ahp_indices_for_current_sweep)

    # --- CALCULS GLOBAUX ÉCHANTILLONNÉS (SANS LES TRACES EXCLUES) ---
    valid_indices = [i for i, excl in enumerate(is_excluded_list) if not excl]

    v_rest_final = np.mean(v_rest_list)
    neg = [i for i, c in enumerate(courants) if c < 0]
    rin, tau = np.nan, np.nan
    if neg:
        neg_s = sorted(neg, key=lambda i: abs(courants[i]))[:4]
        rin = np.polyfit([courants[i] for i in neg_s]+[0], [v_stat[i] for i in neg_s]+[v_rest_final], 1)[0] * (1 if unit_i=="nA" else 1000)
        idx_t = sorted(neg, key=lambda i: abs(courants[i]))[0]
        abf.setSweep(idx_t)
        v_targ = np.mean(abf.sweepY[idx_start-int(sr*0.01):idx_start]) + 0.632*(v_stat[idx_t]-np.mean(abf.sweepY[idx_start-int(sr*0.01):idx_start]))
        cross_t = np.where(abf.sweepY[idx_start:idx_end] <= v_targ)[0]
        if len(cross_t)>0: 
            tau = (cross_t[0]/sr)*1000.0
        tau_fit = fit_membrane_tau(abf.sweepY[:idx_end], idx_start, sr)
    else:
        tau_fit = np.nan

    # Recherche de la Rhéobase uniquement parmi les sweeps valides
    rheo_idx_global = next((i for i in valid_indices if n_spikes[i] > 0), None)
    rheo_v = v_thresh_list[rheo_idx_global] if rheo_idx_global is not None else np.nan
    rheo_i = courants[rheo_idx_global] if rheo_idx_global is not None else np.nan

    return {'unit_i': unit_i, 'unit_v': unit_v, 'sr': sr, 'dt_ms': dt_ms, 'idx_start': idx_start, 'idx_end': idx_end, 'courants': courants, 'v_stat': v_stat, 'v_peak': v_peak, 'v_rest_list': v_rest_list, 'n_spikes': n_spikes, 'v_thresh_list': v_thresh_list, 'ap_amps': ap_amps, 'ap_widths': ap_widths, 'ap_rise': ap_rise, 'ap_decay': ap_decay, 'ap_ahp': ap_ahp, 'sweep_all_ahps_indices': sweep_all_ahps_indices, 'excluded_sweeps': excluded_sweeps, 'is_excluded_list': is_excluded_list, 'valid_indices': valid_indices, 'v_rest_final': v_rest_final, 'rin': rin, 'tau': tau, 'tau_fit': tau_fit, 'window_s': (w_start, w_end), 'depol_block_mv': depol_block_mv, 'rheo_idx_global': rheo_idx_global, 'rheo_v': rheo_v, 'rheo_i': rheo_i}


def analyze_ipsc(abf, dynamic, use_bessel, cutoff, is_outward, threshold,
                 use_amp_filter, amp_limit, use_decay_filter, decay_limit,
                 use_rise_filter, rise_limit, robust_z=False):
    abf.setSweep(0)
    fs, times, dt = abf.dataRate, abf.sweepX, 1000/abf.dataRate
    applied_cutoff = min(cutoff, max(1, int(.95*fs/2)))
    # Ligne de base
    if dynamic:
        raw_data = ndimage.median_filter(abf.sweepY, size=int(0.5 * fs))
        raw_data = abf.sweepY - raw_data
    else:
        raw_data = abf.sweepY - np.median(abf.sweepY)

    # Filtrage
    f_data = raw_data
    if use_bessel:
        nyq = 0.5 * fs
        b, a = signal.bessel(4, applied_cutoff/nyq, btype='low', analog=False)
        f_data = signal.filtfilt(b, a, raw_data)

    # Détection
    detect_trace = f_data if is_outward else -f_data

    best_corr = np.zeros_like(detect_trace)
    decays = [10.0, 20.0, 30.0, 50.0] if is_outward else [2.0, 5.0, 10.0, 15.0]

    t_tmpl = np.arange(0, 30, dt)
    for d in decays:
        tmpl = (np.exp(-t_tmpl/d) - np.exp(-t_tmpl/0.5)) 
        tmpl /= np.max(np.abs(tmpl))
        best_corr = np.maximum(best_corr, signal.correlate(detect_trace, tmpl, mode='same'))
    # With mode='same' the correlation peaks half a template (15 ms) after the event onset.
    # Shift it so that index n corresponds to an event starting at n.
    half = len(t_tmpl) // 2
    best_corr = np.concatenate([best_corr[half:], np.full(half, np.min(best_corr))])

    corr_scale = np.std(best_corr)
    if not np.isfinite(corr_scale) or corr_scale == 0:
        raise ValueError("Le signal ne présente pas de variation détectable après prétraitement.")
    # Classic z-score by default (historical behaviour); the robust median/MAD option
    # matches the AMPA detector and is less inflated by large or frequent events.
    corr_z = robust_z_score(best_corr) if robust_z else (best_corr - np.mean(best_corr)) / corr_scale
    onsets, _ = signal.find_peaks(corr_z, height=threshold, distance=int(0.005 * fs))
    # Event peak = extremum of the filtered trace within 10 ms after the detected onset.
    search = int(0.010 * fs)
    peaks = []
    for onset in onsets:
        p = onset + int(np.argmax(detect_trace[onset:onset + search])) if onset + 1 < len(detect_trace) else onset
        if not peaks or p - peaks[-1] > int(0.002 * fs):
            peaks.append(p)

    valid_ev = []
    k_trace = f_data

    for i, p in enumerate(peaks):
        start, end = p - int(0.005*fs), p + int(0.030*fs)
        if start < 0 or end >= len(k_trace): continue

        l_base = np.mean(k_trace[p-int(0.005*fs):p-int(0.002*fs)])

        if is_outward:
            seg = k_trace[start:end] - l_base
        else:
            seg = -(k_trace[start:end] - l_base)

        amp = np.max(seg)
        rise_1090 = calculate_epsc_rise_time(seg, dt)
        area = integrate.trapezoid(seg, dx=dt)

        estimated_decay = abs(area / amp) if amp > 0 else 0

        # Utilisation de la nouvelle limite absolue
        pass_amp = (not use_amp_filter or amp >= amp_limit)
        pass_decay = (not use_decay_filter or estimated_decay <= decay_limit)
        pass_rise = (not use_rise_filter or rise_1090 <= rise_limit)

        if pass_amp and pass_decay and pass_rise:
            ev = {'idx': p, 'time': times[p], 'amp': amp, 'rise': rise_1090, 'area': abs(area), 'decay': estimated_decay}
            ev['iei'] = (times[p] - valid_ev[-1]['time'])*1000 if valid_ev else np.nan
            valid_ev.append(ev)

    return dict(fs=fs, times=times, dt=dt, f_data=f_data, corr_z=corr_z, valid_ev=valid_ev, applied_cutoff=applied_cutoff)


def robust_z_score(sig):
    med = np.median(sig)
    mad = np.median(np.abs(sig - med))
    if mad == 0: return (sig - np.mean(sig)) / (np.std(sig) + 1e-9)
    return (sig - med) / (1.4826 * mad)

def get_true_peaks(corr_peaks, detect_trace, search_window, fs):
    if len(corr_peaks) == 0: return []
    true_peaks = []
    for cp in corr_peaks:
        start_search = max(0, cp - search_window)
        end_search = min(len(detect_trace), cp + search_window)
        local_max_idx = start_search + np.argmax(detect_trace[start_search:end_search])
        true_peaks.append(local_max_idx)
    true_peaks = sorted(list(set(true_peaks)))
    filtered_peaks = [true_peaks[0]]
    for p in true_peaks[1:]:
        if p - filtered_peaks[-1] > int(0.002 * fs):
            filtered_peaks.append(p)
    return filtered_peaks

def calculate_epsc_rise_time(segment_y, dt):
    """Return the first 10–90% threshold-crossing interval in milliseconds."""
    segment_y = np.asarray(segment_y, dtype=float)
    if segment_y.size < 4 or not np.all(np.isfinite(segment_y)):
        return np.nan
    peak_idx = int(np.argmax(segment_y))
    peak = float(segment_y[peak_idx])
    if peak_idx < 2 or peak <= 0:
        return np.nan

    rising = segment_y[: peak_idx + 1]
    crossings = []
    for fraction in (0.10, 0.90):
        threshold_value = fraction * peak
        above = np.flatnonzero(rising >= threshold_value)
        if not above.size:
            return np.nan
        idx = int(above[0])
        if idx == 0:
            crossings.append(0.0)
        else:
            y0, y1 = rising[idx - 1], rising[idx]
            if y1 == y0:
                crossings.append(idx * dt)
            else:
                crossings.append(((idx - 1) + (threshold_value - y0) / (y1 - y0)) * dt)
    return max(0.0, crossings[1] - crossings[0])

def analyze_epsc(abf, dynamic, use_bessel, cutoff, threshold, use_amp_filter, amp_limit, use_rise_filter, rise_limit,
                 second_pass_factor=0.75):
    """Two-pass sEPSC detection.

    Pass 1: multi-template matched filter, robust z-score. Pass 2: the median waveform of
    pass-1 events becomes the template; amplitudes are least-squares scale factors of that
    template. Because a scaled amplitude underestimates noisy single-point peaks, the
    amplitude filter of pass 2 uses ``second_pass_factor`` × the pass-1 limit (0.75 by default).
    """
    abf.setSweep(0)
    fs, times, dt = abf.dataRate, abf.sweepX, 1000/abf.dataRate
    applied_cutoff = min(cutoff, max(1, int(.95*fs/2)))

    if dynamic:
        raw_data = ndimage.median_filter(abf.sweepY, size=int(0.5 * fs))
        raw_data = abf.sweepY - raw_data
    else:
        raw_data = abf.sweepY - np.median(abf.sweepY)

    f_data = raw_data
    if use_bessel:
        nyq = 0.5 * fs
        b, a = signal.bessel(4, applied_cutoff/nyq, btype='low', analog=False)
        f_data = signal.filtfilt(b, a, raw_data)

    detect_trace = -f_data 
    best_corr_base = np.zeros_like(detect_trace)
    for d in [2.0, 5.0, 10.0, 15.0]:
        t_tmpl = np.arange(0, 20, dt)
        tmpl = (np.exp(-t_tmpl/d) - np.exp(-t_tmpl/0.5)) 
        tmpl /= np.max(np.abs(tmpl))
        best_corr_base = np.maximum(best_corr_base, signal.correlate(detect_trace, tmpl, mode='same'))

    corr_z_base = robust_z_score(best_corr_base)
    peaks_base_corr, _ = signal.find_peaks(corr_z_base, height=threshold, distance=int(0.005 * fs))
    peaks_base = get_true_peaks(peaks_base_corr, detect_trace, search_window=int(0.010 * fs), fs=fs)

    valid_ev_base = []
    window_pre = int(0.005 * fs)
    window_post = int(0.025 * fs)
    extracted_waveforms = []

    for i, p in enumerate(peaks_base):
        start, end = p - window_pre, p + window_post
        if start < 0 or end >= len(f_data): continue

        l_base = np.mean(f_data[p-window_pre:p-int(0.002*fs)])
        seg = -(f_data[start:end] - l_base)
        amp = seg[window_pre] 
        rise_1090 = calculate_epsc_rise_time(seg, dt)

        if (not use_amp_filter or amp >= amp_limit) and (not use_rise_filter or rise_1090 <= rise_limit):
            ev = {'idx': p, 'time': times[p], 'amp_peak': amp, 'rise': rise_1090}
            ev['iei'] = (times[p] - valid_ev_base[-1]['time'])*1000 if valid_ev_base else np.nan
            valid_ev_base.append(ev)
            extracted_waveforms.append(seg)

    # --- PASSE 2 ---
    valid_ev_iter = []
    avg_waveform = np.array([])
    has_waveforms = len(extracted_waveforms) > 5

    if has_waveforms:
        avg_waveform = np.median(extracted_waveforms, axis=0)
        avg_waveform -= np.mean(avg_waveform[:int(0.002*fs)])
        avg_waveform = np.clip(avg_waveform, 0, None)
        if np.max(avg_waveform) > 0: avg_waveform /= np.max(avg_waveform) 

        template_area = integrate.trapezoid(avg_waveform, dx=dt)
        corr_iter = signal.correlate(detect_trace, avg_waveform, mode='same')
        corr_z_iter = robust_z_score(corr_iter)

        peaks_iter_corr, _ = signal.find_peaks(corr_z_iter, height=threshold, distance=int(0.005 * fs))
        peaks_iter = get_true_peaks(peaks_iter_corr, detect_trace, search_window=int(0.010 * fs), fs=fs)

        for i, p in enumerate(peaks_iter):
            start, end = p - window_pre, p + window_post
            if start < 0 or end >= len(f_data): continue

            l_base = np.mean(f_data[p-window_pre:p-int(0.002*fs)])
            seg = -(f_data[start:end] - l_base)
            scale_factor = np.dot(seg, avg_waveform) / (np.dot(avg_waveform, avg_waveform) + 1e-9)

            if (not use_amp_filter or scale_factor >= (amp_limit * second_pass_factor)): 
                ev = {'idx': p, 'time': times[p], 'amp_scaled': scale_factor, 
                      'charge_scaled': scale_factor * template_area, 
                      'rise': calculate_epsc_rise_time(seg, dt)}
                ev['iei'] = (times[p] - valid_ev_iter[-1]['time'])*1000 if valid_ev_iter else np.nan
                valid_ev_iter.append(ev)

    return dict(has_waveforms=has_waveforms, times=times, f_data=f_data,
                corr_z_iter=corr_z_iter if has_waveforms else None,
                valid_ev_iter=valid_ev_iter, valid_ev_base=valid_ev_base,
                avg_waveform=avg_waveform, dt=dt, fs=fs, applied_cutoff=applied_cutoff)


# Backward-compatible name: the IPSC and EPSC detectors share one 10–90 % rise-time definition.
calculate_rise_time_expert = calculate_epsc_rise_time


class _ConcatenatedRecording:
    """Single-sweep view of several sweeps, each centred on its own median."""

    def __init__(self, abf, sweeps):
        pieces = []
        for sweep in sweeps:
            abf.setSweep(sweep)
            y = np.asarray(abf.sweepY, dtype=float)
            pieces.append(y - np.median(y))
        lengths = [len(p) for p in pieces]
        self.dataRate = abf.dataRate
        self.sweepUnitsY = getattr(abf, 'sweepUnitsY', 'pA')
        self.sweepY = np.concatenate(pieces)
        self.sweepX = np.arange(self.sweepY.size) / self.dataRate
        self.junctions = np.cumsum(lengths)[:-1]
        abf.setSweep(0)

    def setSweep(self, sweep, channel=0):
        pass


def analyze_spontaneous(kind, abf, *args, sweeps='all', guard_ms=20.0, **kwargs):
    """Run the AMPA (``kind='ampa'``) or GABA (``'gaba'``) detector on several sweeps.

    Sweeps are centred on their own median and joined end to end. Events whose peak lies
    within ``guard_ms`` of a junction are discarded, the inter-event interval of the first
    event after a junction is set to NaN (the real gap between sweeps is unknown), and the
    returned ``duration_s`` excludes the guard intervals. With a single sweep the result is
    identical to calling the detector directly.
    """
    sweep_list = list(range(abf.sweepCount)) if sweeps == 'all' else list(sweeps)
    if not sweep_list:
        raise ValueError('Aucun sweep sélectionné.')
    source = abf if sweep_list == [0] else _ConcatenatedRecording(abf, sweep_list)
    detector = analyze_epsc if kind == 'ampa' else analyze_ipsc
    result = detector(source, *args, **kwargs)
    fs = result['fs'] if 'fs' in result else abf.dataRate
    junctions = getattr(source, 'junctions', np.array([], dtype=int))
    guard = int(round(guard_ms / 1000.0 * fs))
    n_points = len(result['times'])
    def keep(events):
        out = []
        for ev in events:
            if junctions.size and np.min(np.abs(junctions - ev['idx'])) <= guard:
                continue
            ev = dict(ev)
            if out and junctions.size and np.any((junctions > out[-1]['idx']) & (junctions <= ev['idx'])):
                ev['iei'] = np.nan
            elif out:
                ev['iei'] = (ev['time'] - out[-1]['time']) * 1000
            else:
                ev['iei'] = np.nan
            out.append(ev)
        return out
    for key in ('valid_ev', 'valid_ev_base', 'valid_ev_iter'):
        if key in result and junctions.size:
            result[key] = keep(result[key])
    excluded = min(n_points, 2 * guard * junctions.size)
    result.update(sweeps=sweep_list, junctions_s=(junctions / fs).tolist(),
                  duration_s=(n_points - excluded) / fs)
    return result


def looks_evoked(abf, max_sweeps=30, fraction=0.8):
    """Why an ABF file looks like an evoked recording rather than spontaneous activity, or None.

    Sign used: several sweeps share a stimulus artifact at the same time (detected on the mean
    sweep and present in most of them). Channel units are not used, because Clampex labels are
    often wrong (a current channel called "Vm_Scaled" in mV). Returns ``(time_s, n_sweeps)`` or None.
    """
    from ephys_plasticity import detect_stimuli, stimulus_present
    if abf.sweepCount < 3:
        return None
    sweeps = list(range(min(abf.sweepCount, max_sweeps)))
    traces = []
    for s in sweeps:
        abf.setSweep(s)
        traces.append(np.asarray(abf.sweepY, float))
    n = min(len(x) for x in traces)
    t = np.asarray(abf.sweepX, float)[:n]
    mean = np.mean([x[:n] for x in traces], axis=0)
    stimuli = detect_stimuli(t, mean)
    if not stimuli:
        return None
    s0 = stimuli[0]
    quiet = (max(0.0, s0 - 0.012), max(0.0, s0 - 0.002))
    if quiet[1] - quiet[0] < 0.005:
        return None
    hits = sum(stimulus_present(t, x[:n], s0, quiet) for x in traces)
    return (s0, abf.sweepCount) if hits >= fraction * len(traces) else None
