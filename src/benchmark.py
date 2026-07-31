"""
benchmark.py
------------
A simple charge and discharge schedule to compare the optimization too.

Charges in the morning and discharges at night.
"""

import pandas as pd
import numpy as np
from battery import BatteryConfig
from metrics import total_cost

def run_benchmark(prices: pd.Series, battery: BatteryConfig) -> pd.DataFrame:
    """
    Runs the benchmark

    Parameters
    ----------
    prices : pd.Series
        Hourly LMP prices in $/MWh, indexed 0 to T-1.
    battery : BatteryConfig
        Parameters of the battery

    Returns
    -------
    pd.DataFrame
        Hourly results with T rows and four columns:
        - charge_mw     : MW charged from grid each hour
        - discharge_mw  : MW discharged to grid each hour
        - soc_mwh       : Battery state of charge at start of each hour (MWh)
        - cost_usd      : Net cost of each hour's operation in dollars
    """

    T = len(prices)
    hours = range(T)

    charge_mw = np.zeros(T)
    discharge_mw = np.zeros(T)
    soc_mwh = np.zeros(T)
    cost_usd = np.zeros(T)

    soc = battery.soc_initial_mwh

    for t in hours:
        hour_of_day = t%24

        c = 0.0
        d = 0.0

        if hour_of_day in range(8,17):
            c = min(battery.max_power_mw, battery.soc_max_mwh - soc)
        elif hour_of_day in range(0,7) or hour_of_day in range(21,24):
            d = min(battery.max_power_mw, soc - battery.soc_min_mwh)

        soc_mwh[t] = soc
        charge_mw[t] = c
        discharge_mw[t] = d
        cost_usd[t] = (
            prices.iloc[t]*(1/battery.one_way_efficiency)*c
            - prices.iloc[t]*battery.one_way_efficiency*d
            + battery.degradation_cost_per_mwh*(c + d)
        )

        soc = soc + c - d

    deficit = battery.soc_initial_mwh - soc
    ref_price = prices.iloc[-1:].mean()
    if deficit >= 0:
        cost_usd[-1] += ref_price*(1/battery.one_way_efficiency)*deficit + battery.degradation_cost_per_mwh*deficit
    else:
        cost_usd[-1] += -ref_price*battery.one_way_efficiency*(-deficit) + battery.degradation_cost_per_mwh*(-deficit)
    
    results = pd.DataFrame({
        'charge_mw':    charge_mw,
        'discharge_mw': discharge_mw,
        'soc_mwh':      soc_mwh,
        'cost_usd':     cost_usd,
    })

    return results

if __name__ == "__main__":
    import os
    import sys
    sys.path.append(os.path.dirname(__file__))

    from data_loader import load_sp15_prices

    print("Loading prices...")
    prices_df = load_sp15_prices()
    prices = prices_df['LMP'].reset_index(drop=True)

    battery = BatteryConfig()

    print("Running benchmark strategy...")
    benchmark_results = run_benchmark(prices, battery)

    print("\nBenchmark results summary:")
    print(f"  Total cost:         ${total_cost(benchmark_results):,.2f}")
    print(f"  Total charged:      {benchmark_results['charge_mw'].sum():,.1f} MWh")
    print(f"  Total discharged:   {benchmark_results['discharge_mw'].sum():,.1f} MWh")
    print(f"  Avg daily cycles:   {benchmark_results['charge_mw'].sum() / battery.soc_range_mwh / 365:.2f}")
    print(f"  Hours charging:     {(benchmark_results['charge_mw'] > 0.01).sum()}")
    print(f"  Hours discharging:  {(benchmark_results['discharge_mw'] > 0.01).sum()}")
    print(f"  Hours idle:         {((benchmark_results['charge_mw'] <= 0.01) & (benchmark_results['discharge_mw'] <= 0.01)).sum()}")