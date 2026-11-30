"""Steady-state nitrogen budget and biofilter sizing for recirculating
aquaculture systems (RAS).

Empirical method and coefficients follow two Global Seafood Alliance Advocate
articles: "Flow rate estimation for RAS" and "Estimating biofilter size for
RAS systems" (Losordo and DeLong). Oxygen and alkalinity demands are derived
from the stoichiometry of complete nitrification,

    NH4+ + 2 O2 -> NO3- + 2 H+ + H2O,

and do not include bacterial cell synthesis.

Unit conventions: feed and TAN rates in kg/day, concentrations in mg/L,
flows in L/day, volumes in m3. "TAN" follows the source convention of
1.2 g TAN per g nitrogen; functions that need nitrogen mass convert with
``tan_per_n``.
"""
from __future__ import annotations

from dataclasses import dataclass

__all__ = [
    "N_PER_PROTEIN",
    "TAN_PER_N",
    "O2_PER_N",
    "CACO3_PER_N",
    "max_daily_feed",
    "tan_production",
    "effluent_tan_loss",
    "biofilter_tan_load",
    "biofilter_flow",
    "media_volume",
    "reactor_volume",
    "nitrification_oxygen_demand",
    "nitrification_alkalinity_demand",
    "nitrate_n_steady_state",
    "exchange_for_nitrate_limit",
    "RASBudget",
    "ras_budget",
]

#: g nitrogen per g protein (source articles).
N_PER_PROTEIN = 0.16
#: g TAN per g nitrogen (source articles).
TAN_PER_N = 1.2

_M_N = 14.007
_M_O2 = 2 * 15.999
_M_CACO3 = 40.078 + 12.011 + 3 * 15.999
#: g O2 consumed per g N nitrified (2 mol O2 per mol N).
O2_PER_N = 2 * _M_O2 / _M_N
#: g alkalinity as CaCO3 consumed per g N nitrified (2 eq H+ per mol N).
CACO3_PER_N = 2 * (_M_CACO3 / 2) / _M_N


def _fraction(value: float, label: str) -> float:
    if not 0.0 <= value <= 1.0:
        raise ValueError(f"{label} must be between 0 and 1, got {value}")
    return value


def _positive(value: float, label: str) -> float:
    if value <= 0:
        raise ValueError(f"{label} must be positive, got {value}")
    return value


def _non_negative(value: float, label: str) -> float:
    if value < 0:
        raise ValueError(f"{label} must be non-negative, got {value}")
    return value


def max_daily_feed(tank_volume_m3: float, density_kg_m3: float, feed_rate_fraction: float) -> float:
    """Maximum daily feed in kg/day from tank volume, stocking density, and
    feed rate as a fraction of body weight per day."""
    return (
        _positive(tank_volume_m3, "tank_volume_m3")
        * _positive(density_kg_m3, "density_kg_m3")
        * _fraction(feed_rate_fraction, "feed_rate_fraction")
    )


def tan_production(
    feed_kg_day: float,
    protein_fraction: float,
    n_waste_fraction: float,
    n_per_protein: float = N_PER_PROTEIN,
    tan_per_n: float = TAN_PER_N,
) -> float:
    """TAN production in kg/day.

    ``feed * protein_fraction * n_waste_fraction * n_per_protein * tan_per_n``

    ``n_waste_fraction`` is the share of feed nitrogen not retained by the
    fish. It depends on species and system and has no default.
    """
    return (
        _non_negative(feed_kg_day, "feed_kg_day")
        * _fraction(protein_fraction, "protein_fraction")
        * _fraction(n_waste_fraction, "n_waste_fraction")
        * _positive(n_per_protein, "n_per_protein")
        * _positive(tan_per_n, "tan_per_n")
    )


def effluent_tan_loss(effluent_l_day: float, tank_tan_mg_l: float) -> float:
    """TAN leaving with effluent water, in kg/day."""
    return _non_negative(effluent_l_day, "effluent_l_day") * _non_negative(tank_tan_mg_l, "tank_tan_mg_l") / 1e6


def biofilter_tan_load(
    tan_production_kg_day: float,
    passive_nitrification_fraction: float = 0.0,
    effluent_loss_kg_day: float = 0.0,
) -> float:
    """TAN the biofilter must remove, in kg/day.

    Passive nitrification is the share of production nitrified on tank and
    pipe surfaces outside the biofilter.
    """
    load = (
        _non_negative(tan_production_kg_day, "tan_production_kg_day")
        * (1.0 - _fraction(passive_nitrification_fraction, "passive_nitrification_fraction"))
        - _non_negative(effluent_loss_kg_day, "effluent_loss_kg_day")
    )
    return max(load, 0.0)


def biofilter_flow(load_kg_day: float, tank_tan_mg_l: float, removal_efficiency: float) -> float:
    """Flow through the biofilter in L/day that holds the tank at ``tank_tan_mg_l``.

    Mass balance at steady state: ``Q * removal_efficiency * C_tank = load``.
    ``removal_efficiency`` is the single-pass TAN removal fraction.
    """
    eff = _fraction(removal_efficiency, "removal_efficiency")
    if eff == 0:
        raise ValueError("removal_efficiency must be greater than 0")
    return _non_negative(load_kg_day, "load_kg_day") * 1e6 / (eff * _positive(tank_tan_mg_l, "tank_tan_mg_l"))


def media_volume(load_kg_day: float, vtr_g_m3_day: float) -> float:
    """Biofilter media volume in m3 from the volumetric TAN conversion rate.

    The rate (g TAN per m3 of media per day) depends on the media, filter
    type, and operating conditions. It must come from the manufacturer or
    from measurement and has no default.
    """
    return _non_negative(load_kg_day, "load_kg_day") * 1000.0 / _positive(vtr_g_m3_day, "vtr_g_m3_day")


def reactor_volume(media_volume_m3: float, fill_fraction: float) -> float:
    """Reactor volume in m3 when media occupies ``fill_fraction`` of it."""
    fill = _fraction(fill_fraction, "fill_fraction")
    if fill == 0:
        raise ValueError("fill_fraction must be greater than 0")
    return _non_negative(media_volume_m3, "media_volume_m3") / fill


def nitrification_oxygen_demand(tan_nitrified_kg_day: float, tan_per_n: float = TAN_PER_N) -> float:
    """Oxygen consumed by nitrification, in kg O2/day (stoichiometric)."""
    return _non_negative(tan_nitrified_kg_day, "tan_nitrified_kg_day") / tan_per_n * O2_PER_N


def nitrification_alkalinity_demand(tan_nitrified_kg_day: float, tan_per_n: float = TAN_PER_N) -> float:
    """Alkalinity consumed by nitrification, in kg CaCO3/day (stoichiometric)."""
    return _non_negative(tan_nitrified_kg_day, "tan_nitrified_kg_day") / tan_per_n * CACO3_PER_N


def nitrate_n_steady_state(tan_nitrified_kg_day: float, exchange_l_day: float, tan_per_n: float = TAN_PER_N) -> float:
    """Steady-state nitrate-nitrogen concentration in mg/L.

    Assumes all nitrified nitrogen accumulates as nitrate, no denitrification,
    and nitrate-free make-up water: ``C = N_load / Q_exchange``.
    """
    n_mg = _non_negative(tan_nitrified_kg_day, "tan_nitrified_kg_day") / tan_per_n * 1e6
    return n_mg / _positive(exchange_l_day, "exchange_l_day")


def exchange_for_nitrate_limit(tan_nitrified_kg_day: float, nitrate_n_limit_mg_l: float, tan_per_n: float = TAN_PER_N) -> float:
    """Water exchange in L/day that holds nitrate-nitrogen at a limit."""
    n_mg = _non_negative(tan_nitrified_kg_day, "tan_nitrified_kg_day") / tan_per_n * 1e6
    return n_mg / _positive(nitrate_n_limit_mg_l, "nitrate_n_limit_mg_l")


@dataclass(frozen=True)
class RASBudget:
    """Result of :func:`ras_budget`. Rates per day; see field names for units."""

    feed_kg_day: float
    tan_production_kg_day: float
    effluent_tan_loss_kg_day: float
    passive_nitrification_kg_day: float
    biofilter_load_kg_day: float
    biofilter_flow_l_day: float
    biofilter_flow_m3_hour: float
    media_volume_m3: float
    reactor_volume_m3: float | None
    tan_nitrified_kg_day: float
    oxygen_demand_kg_day: float
    alkalinity_demand_kg_caco3_day: float
    nitrate_n_mg_l: float | None

    def as_dict(self) -> dict[str, float | None]:
        return dict(self.__dict__)


def ras_budget(
    *,
    feed_kg_day: float,
    protein_fraction: float,
    n_waste_fraction: float,
    tank_tan_mg_l: float,
    removal_efficiency: float,
    vtr_g_m3_day: float,
    passive_nitrification_fraction: float = 0.0,
    effluent_l_day: float = 0.0,
    media_fill_fraction: float | None = None,
) -> RASBudget:
    """Run the full steady-state budget for one design point."""
    production = tan_production(feed_kg_day, protein_fraction, n_waste_fraction)
    loss = effluent_tan_loss(effluent_l_day, tank_tan_mg_l)
    passive = production * _fraction(passive_nitrification_fraction, "passive_nitrification_fraction")
    load = biofilter_tan_load(production, passive_nitrification_fraction, loss)
    flow = biofilter_flow(load, tank_tan_mg_l, removal_efficiency)
    media = media_volume(load, vtr_g_m3_day)
    nitrified = load + passive
    return RASBudget(
        feed_kg_day=feed_kg_day,
        tan_production_kg_day=production,
        effluent_tan_loss_kg_day=loss,
        passive_nitrification_kg_day=passive,
        biofilter_load_kg_day=load,
        biofilter_flow_l_day=flow,
        biofilter_flow_m3_hour=flow / 1000.0 / 24.0,
        media_volume_m3=media,
        reactor_volume_m3=None if media_fill_fraction is None else reactor_volume(media, media_fill_fraction),
        tan_nitrified_kg_day=nitrified,
        oxygen_demand_kg_day=nitrification_oxygen_demand(nitrified),
        alkalinity_demand_kg_caco3_day=nitrification_alkalinity_demand(nitrified),
        nitrate_n_mg_l=None if effluent_l_day <= 0 else nitrate_n_steady_state(nitrified, effluent_l_day),
    )
