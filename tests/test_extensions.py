import math

import pytest

import rasbudget as rb


def test_oxygen_demand_matches_ebeling_and_timmons():
    d = rb.oxygen_demand(100.0)
    assert (d.fish, d.nitrifiers, d.heterotrophs) == pytest.approx((25.0, 12.0, 13.0))
    # The source sums the three terms to 0.50 kg of oxygen per kg of feed.
    assert d.total == pytest.approx(50.0)


def test_co2_production_ratio():
    assert rb.co2_production(50.0) == pytest.approx(68.75)
    # 1.375 is the ratio of molar masses, 44 / 32.
    assert rb.gas.CO2_PER_O2 == pytest.approx(44 / 32)


def test_gas_flows_close_their_mass_balances():
    q = rb.flow_for_oxygen(25.0, do_in_mg_l=12.0, do_out_mg_l=6.0)
    assert q * (12.0 - 6.0) / 1e6 == pytest.approx(25.0)
    q = rb.flow_for_co2(34.375, tank_co2_mg_l=15.0, stripping_efficiency=0.6)
    assert q * 0.6 * 15.0 / 1e6 == pytest.approx(34.375)
    with pytest.raises(ValueError):
        rb.flow_for_oxygen(1.0, 5.0, 6.0)


def test_solids():
    tss = rb.tss_production(60.0)
    assert tss == pytest.approx(15.0)                      # 0.25 kg per kg of feed
    assert rb.tss_production(60.0, 0.40) == pytest.approx(24.0)
    q = rb.flow_for_solids(tss, tank_tss_mg_l=10.0, capture_efficiency=0.5)
    assert q * 0.5 * 10.0 / 1e6 == pytest.approx(tss)
    s = rb.sludge_budget(12.0, dry_matter_fraction=0.08, nitrogen_fraction=0.04)
    assert s.wet_sludge_kg_day == pytest.approx(150.0)
    assert s.nitrogen_kg_day == pytest.approx(0.48)
    assert s.phosphorus_kg_day is None


def test_growth_metrics():
    assert rb.feed_conversion_ratio(130.0, 100.0) == pytest.approx(1.3)
    assert rb.specific_growth_rate(100.0, 200.0, 35.0) == pytest.approx(100 * math.log(2) / 35)


def test_nutrient_budget_closes():
    b = rb.nutrient_budget(feed_kg=130.0, feed_fraction=0.40 * 0.16, gain_kg=100.0, fish_fraction=0.027)
    assert b.fed == pytest.approx(8.32)
    assert b.retained == pytest.approx(2.7)
    assert b.fed == pytest.approx(b.retained + b.released)
    assert b.retention_efficiency == pytest.approx(2.7 / 8.32)
    with pytest.raises(ValueError):
        rb.nutrient_budget(10.0, 0.01, 100.0, 0.03)


def test_track_intervals():
    out = rb.track(days=[0, 14, 28], biomass_kg=[100.0, 130.0, 165.0], feed_kg=[39.0, 45.5],
                   protein_fraction=0.40, fish_n_fraction=0.027)
    assert [round(i.fcr, 3) for i in out] == [1.3, 1.3]
    assert out[0].sgr_percent_day == pytest.approx(100 * math.log(1.3) / 14)
    assert out[1].nitrogen.fed == pytest.approx(45.5 * 0.064)
    with pytest.raises(ValueError):
        rb.track([0, 14], [100.0, 130.0], [39.0, 40.0])


def test_aquaponics_balance():
    b = rb.aquaponics_balance(feed_kg_day=2.0, protein_fraction=0.40, n_waste_fraction=0.50,
                              plant_biomass_g_m2_day=8.0, plant_n_fraction=0.04, available_fraction=0.8, plant_area_m2=100.0)
    released = 2000.0 * 0.40 * 0.16 * 0.50
    assert b.nitrogen_released_g_day == pytest.approx(released) == pytest.approx(64.0)
    assert b.nitrogen_available_g_day == pytest.approx(51.2)
    assert b.plant_uptake_g_m2_day == pytest.approx(0.32)
    assert b.area_for_balance_m2 == pytest.approx(160.0)
    assert b.feed_per_area_g_m2_day == pytest.approx(12.5)
    assert b.uptake_fraction == pytest.approx(100.0 / 160.0)
    assert b.nitrogen_surplus_g_day == pytest.approx(51.2 - 32.0)


def test_aquaponics_surplus_area_takes_everything():
    b = rb.aquaponics_balance(feed_kg_day=1.0, protein_fraction=0.35, n_waste_fraction=0.6,
                              plant_biomass_g_m2_day=10.0, plant_n_fraction=0.05, plant_area_m2=1000.0)
    assert b.uptake_fraction == 1.0 and b.nitrogen_surplus_g_day == 0.0


def test_released_nitrogen_agrees_with_tan_production():
    # TAN is expressed at 1.2 g per g of nitrogen in the core module.
    tan = rb.tan_production(2.0, 0.40, 0.50)
    b = rb.aquaponics_balance(feed_kg_day=2.0, protein_fraction=0.40, n_waste_fraction=0.50, plant_biomass_g_m2_day=8.0, plant_n_fraction=0.04)
    assert b.nitrogen_released_g_day == pytest.approx(tan * 1000 / rb.TAN_PER_N)
