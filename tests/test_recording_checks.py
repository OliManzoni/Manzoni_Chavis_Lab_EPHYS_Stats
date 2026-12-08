"""Checks added after a real whole-cell recording: mislabeled channels, stimulus loss, window placement."""
import numpy as np
from ephys_plasticity import (command_likeness, guess_current_channel, detect_stimuli, stimulus_present,
                              stimulation_end, default_windows)

FS = 10000


def sweep(stim=True, seed=0, amp=120.0):
    rng = np.random.default_rng(seed)
    t = np.arange(int(0.5 * FS)) / FS
    i = rng.normal(0, 2, t.size)
    command = np.full(t.size, -70.0)
    tp = (t >= .0156) & (t < .1156)
    command[tp] = -72.0
    i[tp] -= 8
    i[np.argmin(abs(t - .0156))] -= 200
    i[np.argmin(abs(t - .1156))] += 200
    for s in (.2656, .3156):
        if stim:
            k = np.argmin(abs(t - s))
            i[k:k + 3] += 500
            after = t >= s + .002
            i[after] -= amp * (np.exp(-(t[after] - s - .002) / .008) - np.exp(-(t[after] - s - .002) / .001))
    return t, i, command


def test_mislabeled_current_channel_is_found():
    t, i, c = sweep()
    voltage = c + np.random.default_rng(1).normal(0, .05, c.size)
    assert command_likeness(voltage, c) < 1 < command_likeness(i, c)
    assert guess_current_channel([i, voltage], c) == 0
    assert guess_current_channel([voltage, i], c) == 1
    assert guess_current_channel([i, i], c) is None


def test_stimuli_found_outside_test_pulse_and_windows_placed():
    t, i, c = sweep()
    stims = detect_stimuli(t, i, exclude=[(.0146, .0176), (.1146, .1176)])
    assert len(stims) == 2 and abs(stims[0] - .2656) < .0005 and abs(stims[1] - .3156) < .0005
    w = default_windows(stims, t[-1])
    assert w['zero'][1] < stims[0] < w['peak'][0] < w['peak'][1] < stims[1] < w['peak2'][0]


def test_stimulus_loss_is_located():
    present = []
    for k in range(40):
        t, i, _ = sweep(stim=k < 25, seed=k)
        present.append(stimulus_present(t, i, .2656, (.25, .264)))
    assert all(present[:25]) and not any(present[25:])
    assert stimulation_end(present) == 24
    assert stimulation_end([True] * 30) is None
    assert stimulation_end([True, False, True] * 10) is None


def test_evoked_file_is_recognized_on_spontaneous_pages(tmp_path):
    import pyabf
    from ephys_analysis import looks_evoked
    evoked = np.array([sweep(seed=k)[1] for k in range(12)], dtype=np.float32)
    quiet = np.array([np.random.default_rng(k).normal(0, 3, 5000) for k in range(12)], dtype=np.float32)
    found = {}
    for name, data in (('evoked', evoked), ('quiet', quiet)):
        path = tmp_path / f'{name}.abf'
        pyabf.abfWriter.writeABF1(data, str(path), sampleRateHz=FS, units='pA')
        found[name] = looks_evoked(pyabf.ABF(str(path)))
    assert found['quiet'] is None
    assert found['evoked'] is not None and abs(found['evoked'][0] - .0156) < .3 and found['evoked'][1] == 12
