# rasbudget

Steady-state nitrogen budget and biofilter sizing for recirculating aquaculture systems (RAS).

Status: version 0.1.0. Not yet published to PyPI. No distribution named `rasbudget` existed on PyPI on 2026-11-29. This is a preliminary sizing aid and does not replace engineering design.

## Install

```
pip install -e ".[test]"
pytest
```

Requires Python 3.10 or later. No third-party dependencies.

## Use

```python
import rasbudget as rb

b = rb.ras_budget(
    feed_kg_day=60, protein_fraction=0.40, n_waste_fraction=0.50,
    tank_tan_mg_l=1.5, removal_efficiency=0.50, vtr_g_m3_day=350,
    passive_nitrification_fraction=0.20, effluent_l_day=5000,
    media_fill_fraction=0.70,
)
b.biofilter_flow_m3_hour
b.media_volume_m3
b.oxygen_demand_kg_day
```

Command line:

```
python -m rasbudget --feed 60 --protein 0.4 --n-waste 0.5 --tank-tan 1.5 --efficiency 0.5 --vtr 350
```

## Method

| Quantity | Relation | Basis |
|---|---|---|
| TAN production | feed x protein fraction x N waste fraction x 0.16 x 1.2 | source articles |
| Effluent TAN loss | exchange volume x tank TAN | mass balance |
| Biofilter load | production x (1 - passive fraction) - effluent loss | mass balance |
| Biofilter flow | load / (removal efficiency x tank TAN) | mass balance |
| Media volume | load / VTR | source articles |
| Oxygen demand | 4.57 g O2 per g N nitrified | stoichiometry |
| Alkalinity demand | 7.14 g CaCO3 per g N nitrified | stoichiometry |
| Nitrate-N at steady state | N nitrified / exchange volume | mass balance, no denitrification |

Three inputs have no defaults because they depend on species, media, and operating conditions: the nitrogen waste fraction, the single-pass removal efficiency, and the volumetric TAN conversion rate (VTR). Take them from measurement or the media manufacturer.

TAN follows the source convention of 1.2 g TAN per g nitrogen. Oxygen, alkalinity, and nitrate results are computed on a nitrogen basis.

## Validation

`tests/test_worked_examples.py` reproduces the worked examples in the two source articles: 60 kg/day feed, 2.3 kg TAN/day, 1.84 kg/day to the biofilter, 2,453,333 L/day of flow, 25.6 m3 of trickling filter media, 6.57 m3 of moving-bed media, and a 9.4 m3 reactor. The articles round intermediate values, so end-to-end comparisons use a 0.5 percent tolerance.

## Further modules

| Module | What it computes | Basis |
|---|---|---|
| `rasbudget.gas` | Oxygen demand split by fish, nitrifiers, and heterotrophs; carbon dioxide production; flows that meet oxygen demand and hold a carbon dioxide limit | Ebeling and Timmons (2012); mass balance |
| `rasbudget.solids` | Suspended solids production, filter flow for a tank limit, sludge mass and nutrient content | Ebeling and Timmons (2012); mass balance |
| `rasbudget.feed` | Feed conversion ratio, specific growth rate, per-interval tracking, nutrient retention | Standard definitions |
| `rasbudget.aquaponics` | Plant area that balances fish nitrogen release, uptake fraction, and nitrogen surplus | Mass balance |

```python
rb.oxygen_demand(60).total                       # kg O2/day
rb.co2_production(rb.oxygen_demand(60).total)    # kg CO2/day
rb.tss_production(60)                            # kg dry solids/day
rb.aquaponics_balance(feed_kg_day=2, protein_fraction=0.40, n_waste_fraction=0.50,
                      plant_biomass_g_m2_day=8, plant_n_fraction=0.04).area_for_balance_m2
```

Sourced defaults: 0.25, 0.12, and 0.13 kg of oxygen per kg of feed for fish, nitrifiers, and heterotrophs; 1.375 g of carbon dioxide per g of oxygen; 0.25 kg of suspended solids per kg of feed (range 0.20 to 0.40). The source warns that heterotrophic oxygen demand rises when solids removal is poor.

Fish nitrogen and phosphorus content, plant nitrogen content, sludge composition, capture efficiencies, and stripping efficiencies have no defaults. They must come from analysis or measurement.

## Not included

Temperature or pH effects on nitrification, denitrification, un-ionized ammonia, gas transfer equipment design, and dynamic behaviour.

## References

- Ebeling, J. M., and M. B. Timmons. 2012. Recirculating Aquaculture Systems. Chapter 11 in Aquaculture Production Systems. doi:10.1002/9781118250105.ch11

- Losordo, T. M., and D. P. DeLong. 2015. Flow rate estimation for RAS. Global Seafood Alliance Advocate. https://www.globalseafood.org/advocate/flow-rate-estimation-for-ras/
- Losordo, T. M., and D. P. DeLong. Estimating biofilter size for RAS systems. Global Seafood Alliance Advocate. https://www.globalseafood.org/advocate/estimating-biofilter-size-for-ras-systems/

## License

MIT.
