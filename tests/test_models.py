import pytest
from app import Case, simulate

def test_equilibrium():
    r=simulate(Case())
    assert 2100 < r['metrics']['Adiabatic T [K]'] < 2350
    assert sum(r['composition'].values()) == pytest.approx(1)
    assert 16 < r['metrics']['Oxidizer/fuel [kg/kg]'] < 18

def test_sweep():
    r=simulate(Case(mode='sweep',points=5))
    assert len(r['series']['Temperature [K]'])==5

def test_invalid_species():
    with pytest.raises(Exception): simulate(Case(fuel='NOT_A_SPECIES:1'))
