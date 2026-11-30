"""Command line interface: ``python -m rasbudget --help``."""
from __future__ import annotations

import argparse
import json

from .core import ras_budget


def main(argv: list[str] | None = None) -> int:
    p = argparse.ArgumentParser(prog="rasbudget", description="Steady-state RAS nitrogen budget and biofilter sizing.")
    p.add_argument("--feed", type=float, required=True, help="feed rate, kg/day")
    p.add_argument("--protein", type=float, required=True, help="feed protein fraction, 0 to 1")
    p.add_argument("--n-waste", type=float, required=True, help="fraction of feed nitrogen not retained by fish")
    p.add_argument("--tank-tan", type=float, required=True, help="target tank TAN, mg/L")
    p.add_argument("--efficiency", type=float, required=True, help="single-pass biofilter TAN removal fraction")
    p.add_argument("--vtr", type=float, required=True, help="volumetric TAN conversion rate, g TAN/m3 media/day")
    p.add_argument("--passive", type=float, default=0.0, help="passive nitrification fraction (default 0)")
    p.add_argument("--effluent", type=float, default=0.0, help="water exchange, L/day (default 0)")
    p.add_argument("--fill", type=float, default=None, help="media fill fraction of the reactor")
    a = p.parse_args(argv)
    result = ras_budget(
        feed_kg_day=a.feed, protein_fraction=a.protein, n_waste_fraction=a.n_waste,
        tank_tan_mg_l=a.tank_tan, removal_efficiency=a.efficiency, vtr_g_m3_day=a.vtr,
        passive_nitrification_fraction=a.passive, effluent_l_day=a.effluent,
        media_fill_fraction=a.fill,
    )
    print(json.dumps(result.as_dict(), indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
