"""Feed, growth, and nutrient retention.

Definitions
-----------
Feed conversion ratio: feed mass / wet weight gain.
Specific growth rate: 100 * ln(final weight / initial weight) / days, percent per day.
Feed nitrogen: feed * protein fraction * 0.16.
"""
from __future__ import annotations

import math
from dataclasses import dataclass
from typing import Sequence

from .core import N_PER_PROTEIN

__all__ = ["feed_conversion_ratio", "specific_growth_rate", "NutrientBudget", "nutrient_budget", "Interval", "track"]


def feed_conversion_ratio(feed_kg: float, gain_kg: float) -> float:
    if feed_kg < 0:
        raise ValueError("feed_kg must be non-negative")
    if gain_kg <= 0:
        raise ValueError("gain_kg must be positive")
    return feed_kg / gain_kg


def specific_growth_rate(initial_kg: float, final_kg: float, days: float) -> float:
    if initial_kg <= 0 or final_kg <= 0 or days <= 0:
        raise ValueError("weights and days must be positive")
    return 100.0 * math.log(final_kg / initial_kg) / days


@dataclass(frozen=True)
class NutrientBudget:
    """Masses in kg over the period."""

    fed: float
    retained: float
    released: float
    retention_efficiency: float


def nutrient_budget(feed_kg: float, feed_fraction: float, gain_kg: float, fish_fraction: float) -> NutrientBudget:
    """Budget for one nutrient.

    ``feed_fraction`` is the nutrient share of the feed and ``fish_fraction``
    its share of fish wet weight. For nitrogen, ``feed_fraction`` is the
    protein fraction times 0.16. The fish fraction must come from analysis.
    """
    for name, v in (("feed_fraction", feed_fraction), ("fish_fraction", fish_fraction)):
        if not 0 <= v <= 1:
            raise ValueError(f"{name} must be between 0 and 1")
    if feed_kg < 0 or gain_kg < 0:
        raise ValueError("masses must be non-negative")
    fed = feed_kg * feed_fraction
    retained = gain_kg * fish_fraction
    if retained > fed:
        raise ValueError("retained nutrient exceeds nutrient fed; check the fractions")
    return NutrientBudget(fed, retained, fed - retained, retained / fed if fed else 0.0)


@dataclass(frozen=True)
class Interval:
    days: float
    feed_kg: float
    gain_kg: float
    fcr: float
    sgr_percent_day: float
    nitrogen: NutrientBudget | None


def track(
    days: Sequence[float],
    biomass_kg: Sequence[float],
    feed_kg: Sequence[float],
    protein_fraction: float | None = None,
    fish_n_fraction: float | None = None,
) -> list[Interval]:
    """Per-interval performance from sampling records.

    ``days`` and ``biomass_kg`` are the sample days and the biomass measured on
    them. ``feed_kg[i]`` is the feed given between sample ``i`` and ``i + 1``.
    """
    if len(days) != len(biomass_kg) or len(feed_kg) != len(days) - 1:
        raise ValueError("need n sample days, n biomass values, and n - 1 feed totals")
    out = []
    for i in range(len(days) - 1):
        span = days[i + 1] - days[i]
        gain = biomass_kg[i + 1] - biomass_kg[i]
        nitrogen = None
        if protein_fraction is not None and fish_n_fraction is not None:
            nitrogen = nutrient_budget(feed_kg[i], protein_fraction * N_PER_PROTEIN, gain, fish_n_fraction)
        out.append(Interval(span, feed_kg[i], gain, feed_conversion_ratio(feed_kg[i], gain),
                            specific_growth_rate(biomass_kg[i], biomass_kg[i + 1], span), nitrogen))
    return out
