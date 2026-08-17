import pytest
from ods.engine.coi_prefilter import passes_coi_filter

def test_coi_prefilter_passes():
    assert passes_coi_filter(250000, 150000, 1000) == True

def test_coi_prefilter_fails():
    assert passes_coi_filter(5000, 10000, 1000) == False

def test_coi_prefilter_zero_lot_size():
    assert passes_coi_filter(1000000, 1000000, 0) == False
