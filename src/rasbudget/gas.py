"""Oxygen and carbon dioxide budgets.

Coefficients are the design values of Ebeling and Timmons (2012),
"Recirculating Aquaculture Systems", chapter 11 of Aquaculture Production
Systems (doi:10.1002/9781118250105.ch11): oxygen consumed per kg of feed is
0.25 kg by fish, 0.12 kg by nitrifying bacteria, and 0.13 kg by heterotrophic
bacteria, and 1.375 g of carbon dioxide is produced per g of oxygen consumed.
The same source notes that heterotrophic demand rises when solids removal is
poor, so each coefficient is an argument.
"""
from __future__ import annotations

from dataclasses import dataclass

__all__ = ["O2_PER_FEED_FISH", "O2_PER_FEED_NITRIFIERS", "O2_PER_FEED_HETEROTROPHS", "CO2_PER_O2",
           "OxygenDemand", "oxygen_demand", "co2_production", "flow_for_oxygen", "flow_for_co2"]

O2_PER_FEED_FISH = 0.25
O2_PER_FEED_NITRIFIERS = 0.12
O2_PER_FEED_HETEROTROPHS = 0.13
CO2_PER_O2 = 1.375


def _nn(value: float, label: str) -> float:
    if value < 0:
        raise ValueError(f"{label} must be non-negative, got {value}")
    return value


@dataclass(frozen=True)
class OxygenDemand:
    """Oxygen consumed, kg per day."""

    fish: float
    nitrifiers: float
    heterotrophs: float

    @property
    def total(self) -> float:
        return self.fish + self.nitrifiers + self.heterotrophs


def oxygen_demand(
    feed_kg_day: float,
    fish: float = O2_PER_FEED_FISH,
    nitrifiers: float = O2_PER_FEED_NITRIFIERS,
    heterotrophs: float = O2_PER_FEED_HETEROTROPHS,
) -> OxygenDemand:
    """Oxygen demand from feed rate, split by consumer."""
    f = _nn(feed_kg_day, "feed_kg_day")
    return OxygenDemand(f * _nn(fish, "fish"), f * _nn(nitrifiers, "nitrifiers"), f * _nn(heterotrophs, "heterotrophs"))


def co2_production(o2_consumed_kg_day: float, co2_per_o2: float = CO2_PER_O2) -> float:
    """Carbon dioxide produced, kg per day."""
    return _nn(o2_consumed_kg_day, "o2_consumed_kg_day") * _nn(co2_per_o2, "co2_per_o2")


def flow_for_oxygen(o2_demand_kg_day: float, do_in_mg_l: float, do_out_mg_l: float) -> float:
    """Flow in L/day that delivers the oxygen demand.

    ``do_in_mg_l`` is the dissolved oxygen of water entering the tank and
    ``do_out_mg_l`` the lowest acceptable level leaving it.
    """
    if do_in_mg_l <= do_out_mg_l:
        raise ValueError("do_in_mg_l must exceed do_out_mg_l")
    return _nn(o2_demand_kg_day, "o2_demand_kg_day") * 1e6 / (do_in_mg_l - do_out_mg_l)


def flow_for_co2(co2_production_kg_day: float, tank_co2_mg_l: float, stripping_efficiency: float) -> float:
    """Flow in L/day through a degasser that holds the tank at ``tank_co2_mg_l``.

    Mass balance at steady state: ``Q * stripping_efficiency * C_tank = production``.
    """
    if not 0 < stripping_efficiency <= 1:
        raise ValueError("stripping_efficiency must be in (0, 1]")
    if tank_co2_mg_l <= 0:
        raise ValueError("tank_co2_mg_l must be positive")
    return _nn(co2_production_kg_day, "co2_production_kg_day") * 1e6 / (stripping_efficiency * tank_co2_mg_l)
