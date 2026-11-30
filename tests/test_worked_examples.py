"""Regression against the worked examples in two Global Seafood Alliance
Advocate articles, "Flow rate estimation for RAS" and "Estimating biofilter
size for RAS systems", retrieved 2026-11-29.

The articles round intermediate values (2.30 and 1.84 kg TAN/day), so
comparisons to their final figures use a 0.5 percent tolerance.
"""
import pytest

import rasbudget as rb

ARTICLE = 5e-3


def test_max_daily_feed():
    # 50 m3 tank, 80 kg/m3, 1.5 percent body weight per day -> 60 kg/day
    assert rb.max_daily_feed(50, 80, 0.015) == pytest.approx(60.0)


def test_tan_production():
    # 60 kg/day of 40 percent protein feed, 50 percent of nitrogen wasted -> 2.3 kg TAN/day
    assert rb.tan_production(60, 0.40, 0.50) == pytest.approx(2.30, rel=ARTICLE)


def test_effluent_loss():
    # 5,000 L/day at 1.5 mg/L -> 7.5 g/day
    assert rb.effluent_tan_loss(5000, 1.5) == pytest.approx(0.0075)


def test_biofilter_load_with_passive_nitrification():
    # 20 percent passive nitrification -> 1.84 kg/day to the biofilter
    assert rb.biofilter_tan_load(2.30, 0.20) == pytest.approx(1.84)


def test_biofilter_flow():
    # 1.84 kg/day, 1.5 mg/L tank TAN, 50 percent removal -> 2,453,333 L/day
    assert rb.biofilter_flow(1.84, 1.5, 0.50) == pytest.approx(2_453_333, rel=1e-6)
    # Doubling the tank TAN halves the flow.
    assert rb.biofilter_flow(1.84, 3.0, 0.50) == pytest.approx(2_453_333 / 2, rel=1e-6)


def test_trickling_filter_media_volume():
    # 2,300 g/day at 90 g TAN/m3/day -> about 25.6 m3 (article states 25 m3)
    assert rb.media_volume(2.30, 90) == pytest.approx(25.56, rel=1e-3)


def test_moving_bed_media_and_reactor_volume():
    # 2,300 g/day at 350 g TAN/m3/day -> 6.57 m3 media; 70 percent fill -> about 9.4 m3
    media = rb.media_volume(2.30, 350)
    assert media == pytest.approx(6.57, rel=1e-3)
    assert rb.reactor_volume(media, 0.70) == pytest.approx(9.4, rel=ARTICLE)


def test_full_budget_reproduces_article_flow():
    b = rb.ras_budget(feed_kg_day=60, protein_fraction=0.40, n_waste_fraction=0.50,
                      tank_tan_mg_l=1.5, removal_efficiency=0.50, vtr_g_m3_day=350,
                      passive_nitrification_fraction=0.20, media_fill_fraction=0.70)
    assert b.biofilter_flow_l_day == pytest.approx(2_453_333, rel=ARTICLE)
    assert b.biofilter_flow_m3_hour == pytest.approx(102, rel=ARTICLE)
    assert b.nitrate_n_mg_l is None
