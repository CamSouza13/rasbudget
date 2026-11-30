import pytest

import rasbudget as rb


def test_stoichiometric_constants():
    # 2 mol O2 per mol N; 1 mol CaCO3 (2 eq) per mol N
    assert rb.O2_PER_N == pytest.approx(2 * 31.998 / 14.007)
    assert rb.O2_PER_N == pytest.approx(4.57, abs=0.005)
    assert rb.CACO3_PER_N == pytest.approx(100.086 / 14.007)
    assert rb.CACO3_PER_N == pytest.approx(7.14, abs=0.01)


def test_oxygen_and_alkalinity_use_nitrogen_mass():
    assert rb.nitrification_oxygen_demand(1.2) == pytest.approx(rb.O2_PER_N)
    assert rb.nitrification_alkalinity_demand(1.2) == pytest.approx(rb.CACO3_PER_N)


def test_nitrate_balance_round_trip():
    q = rb.exchange_for_nitrate_limit(2.4, 100.0)
    assert q == pytest.approx(2.0e6 / 100.0)
    assert rb.nitrate_n_steady_state(2.4, q) == pytest.approx(100.0)


def test_budget_mass_balance_closes():
    b = rb.ras_budget(feed_kg_day=60, protein_fraction=0.40, n_waste_fraction=0.50,
                      tank_tan_mg_l=1.5, removal_efficiency=0.50, vtr_g_m3_day=350,
                      passive_nitrification_fraction=0.20, effluent_l_day=5000)
    total = b.biofilter_load_kg_day + b.passive_nitrification_kg_day + b.effluent_tan_loss_kg_day
    assert total == pytest.approx(b.tan_production_kg_day)
    assert b.tan_nitrified_kg_day == pytest.approx(b.tan_production_kg_day - b.effluent_tan_loss_kg_day)
    removed = b.biofilter_flow_l_day * 0.50 * 1.5 / 1e6
    assert removed == pytest.approx(b.biofilter_load_kg_day)


@pytest.mark.parametrize("kwargs", [
    dict(protein_fraction=1.2), dict(n_waste_fraction=-0.1), dict(tank_tan_mg_l=0),
    dict(removal_efficiency=0), dict(vtr_g_m3_day=0), dict(passive_nitrification_fraction=2),
])
def test_invalid_inputs_raise(kwargs):
    base = dict(feed_kg_day=60, protein_fraction=0.40, n_waste_fraction=0.50,
                tank_tan_mg_l=1.5, removal_efficiency=0.50, vtr_g_m3_day=350)
    base.update(kwargs)
    with pytest.raises(ValueError):
        rb.ras_budget(**base)


def test_cli(capsys):
    from rasbudget.__main__ import main
    assert main(["--feed", "60", "--protein", "0.4", "--n-waste", "0.5", "--tank-tan", "1.5",
                 "--efficiency", "0.5", "--vtr", "350"]) == 0
    assert '"media_volume_m3"' in capsys.readouterr().out
