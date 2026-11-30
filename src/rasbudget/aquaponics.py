"""Coupled fish and plant nitrogen balance for aquaponics.

Nitrogen released by the fish is feed nitrogen that they do not retain. Plants
take up nitrogen in proportion to the biomass they produce. The balance
finds the plant area whose uptake matches the nitrogen supplied.
"""
from __future__ import annotations

from dataclasses import dataclass

from .core import N_PER_PROTEIN

__all__ = ["AquaponicsBalance", "aquaponics_balance"]


@dataclass(frozen=True)
class AquaponicsBalance:
    nitrogen_released_g_day: float
    nitrogen_available_g_day: float
    plant_uptake_g_m2_day: float
    area_for_balance_m2: float
    feed_per_area_g_m2_day: float
    plant_area_m2: float | None
    uptake_fraction: float | None
    nitrogen_surplus_g_day: float | None


def aquaponics_balance(
    *,
    feed_kg_day: float,
    protein_fraction: float,
    n_waste_fraction: float,
    plant_biomass_g_m2_day: float,
    plant_n_fraction: float,
    available_fraction: float = 1.0,
    plant_area_m2: float | None = None,
) -> AquaponicsBalance:
    """Balance fish nitrogen release against plant uptake.

    n_waste_fraction : share of feed nitrogen the fish do not retain.
    plant_biomass_g_m2_day : total dry biomass productivity of the crop.
    plant_n_fraction : nitrogen share of plant dry biomass, from analysis.
    available_fraction : share of released nitrogen that reaches the plants in
        dissolved form. The rest leaves with solids or as gas.
    """
    for name, v in (("protein_fraction", protein_fraction), ("n_waste_fraction", n_waste_fraction),
                    ("plant_n_fraction", plant_n_fraction), ("available_fraction", available_fraction)):
        if not 0 <= v <= 1:
            raise ValueError(f"{name} must be between 0 and 1")
    if feed_kg_day < 0 or plant_biomass_g_m2_day <= 0 or plant_n_fraction == 0:
        raise ValueError("feed must be non-negative and plant uptake positive")
    released = feed_kg_day * 1000.0 * protein_fraction * N_PER_PROTEIN * n_waste_fraction
    available = released * available_fraction
    uptake = plant_biomass_g_m2_day * plant_n_fraction
    area = available / uptake
    frac = surplus = None
    if plant_area_m2 is not None:
        if plant_area_m2 < 0:
            raise ValueError("plant_area_m2 must be non-negative")
        taken = min(available, plant_area_m2 * uptake)
        frac = taken / available if available else 0.0
        surplus = available - taken
    return AquaponicsBalance(released, available, uptake, area,
                             feed_kg_day * 1000.0 / area if area else float("inf"), plant_area_m2, frac, surplus)
