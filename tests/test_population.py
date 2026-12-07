import numpy as np
import pandas as pd
import pytest
from ephys_plasticity import population_time_course


def test_animals_weigh_equally_whatever_their_cell_count():
    rows = []
    # animal A1: 3 cells at 200 %, animal A2: 1 cell at 100 % -> animal mean 150 %, cell mean 175 %
    for cell, value in [('c1', 200), ('c2', 200), ('c3', 200)]:
        rows += [dict(Condition='LTP', Animal_ID='A1', Cell_ID=cell, Time_min=t, Amp_norm=value) for t in (30.2, 30.6)]
    rows += [dict(Condition='LTP', Animal_ID='A2', Cell_ID='d1', Time_min=t, Amp_norm=100) for t in (30.1, 30.5, 30.9)]
    df = pd.DataFrame(rows)
    _, by_animal = population_time_course(df, 'Amp', 1., 'Animal_ID')
    _, by_cell = population_time_course(df, 'Amp', 1., 'Cell_ID')
    assert by_animal.Mean.iloc[0] == pytest.approx(150)
    assert by_animal.N.iloc[0] == 2
    assert by_cell.Mean.iloc[0] == pytest.approx(175)
    assert by_cell.N.iloc[0] == 4
    assert by_animal.Time_min.iloc[0] == pytest.approx(30.5)


def test_excluded_sweeps_are_left_out():
    df = pd.DataFrame(dict(Condition='x', Animal_ID='a', Cell_ID='c', Time_min=[1.1, 1.2],
                           Amp_norm=[100, 900], Included=[True, False]))
    _, summary = population_time_course(df, 'Amp', 1., 'Animal_ID')
    assert summary.Mean.iloc[0] == 100
