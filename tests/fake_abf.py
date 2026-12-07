"""Minimal in-memory stand-in for pyabf.ABF used by the numerical tests."""
import numpy as np


class FakeABF:
    def __init__(self, sweeps_y, sweeps_c, rate, units_y, units_c):
        self._y = [np.asarray(y, float) for y in sweeps_y]
        self._c = [np.asarray(c, float) for c in sweeps_c]
        self.dataRate = rate
        self.sweepUnitsY, self.sweepUnitsC = units_y, units_c
        self.sweepCount = len(self._y)
        self.sweepList = list(range(self.sweepCount))
        self.sweepPointCount = len(self._y[0])
        self.sweepLengthSec = self.sweepPointCount / rate
        self.setSweep(0)

    def setSweep(self, sweep):
        self.sweepNumber = sweep
        self.sweepY, self.sweepC = self._y[sweep], self._c[sweep]
        self.sweepX = np.arange(len(self.sweepY)) / self.dataRate
