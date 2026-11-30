"""Suspended solids budget.

Ebeling and Timmons (2012) estimate total suspended solids production as
0.25 kg per kg of feed on a dry matter basis, with a range of 0.20 to 0.40.
"""
from __future__ import annotations

from dataclasses import dataclass

__all__ = ["TSS_PER_FEED", "tss_production", "flow_for_solids", "SludgeBudget", "sludge_budget"]

TSS_PER_FEED = 0.25


def tss_production(feed_kg_day: float, tss_per_feed: float = TSS_PER_FEED) -> float:
    """Suspended solids produced, kg dry matter per day."""
    if feed_kg_day < 0 or tss_per_feed < 0:
        raise ValueError("inputs must be non-negative")
    return feed_kg_day * tss_per_feed


def flow_for_solids(tss_production_kg_day: float, tank_tss_mg_l: float, capture_efficiency: float) -> float:
    """Flow in L/day through the solids filter that holds the tank at ``tank_tss_mg_l``.

    Mass balance at steady state: ``Q * capture_efficiency * C_tank = production``.
    """
    if not 0 < capture_efficiency <= 1:
        raise ValueError("capture_efficiency must be in (0, 1]")
    if tank_tss_mg_l <= 0:
        raise ValueError("tank_tss_mg_l must be positive")
    if tss_production_kg_day < 0:
        raise ValueError("tss_production_kg_day must be non-negative")
    return tss_production_kg_day * 1e6 / (capture_efficiency * tank_tss_mg_l)


@dataclass(frozen=True)
class SludgeBudget:
    dry_solids_kg_day: float
    wet_sludge_kg_day: float
    nitrogen_kg_day: float | None
    phosphorus_kg_day: float | None


def sludge_budget(
    tss_captured_kg_day: float,
    dry_matter_fraction: float,
    nitrogen_fraction: float | None = None,
    phosphorus_fraction: float | None = None,
) -> SludgeBudget:
    """Wet sludge mass and its nutrient content.

    ``dry_matter_fraction`` is the dry solids share of the wet sludge. The
    nutrient fractions are shares of dry solids and must come from analysis.
    """
    if not 0 < dry_matter_fraction <= 1:
        raise ValueError("dry_matter_fraction must be in (0, 1]")
    if tss_captured_kg_day < 0:
        raise ValueError("tss_captured_kg_day must be non-negative")
    for name, v in (("nitrogen_fraction", nitrogen_fraction), ("phosphorus_fraction", phosphorus_fraction)):
        if v is not None and not 0 <= v <= 1:
            raise ValueError(f"{name} must be between 0 and 1")
    return SludgeBudget(
        tss_captured_kg_day, tss_captured_kg_day / dry_matter_fraction,
        None if nitrogen_fraction is None else tss_captured_kg_day * nitrogen_fraction,
        None if phosphorus_fraction is None else tss_captured_kg_day * phosphorus_fraction)
