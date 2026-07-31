"""
optimizer.py
-----------------
Solves the battery dispatch linear program using PuLP.

Minimizes costs given LMP prices and a BatteryConfig by finding the optimal charge/discharge schedule.

LP follows Wang & Zhang (2018) design at the start of their paper. Also includes a degradation cost.

Parameters
    ----------
    prices : pd.Series
        Hourly LMP prices in $/MWh, indexed 0 to T-1.
        Negative prices are valid and treated as charging opportunities.
    battery : BatteryConfig
        Physical and economic parameters of the battery including
        capacity, power limits, efficiency, and degradation cost.

    Returns
    -------
    pd.DataFrame
        Hourly results with T rows and four columns:
        - charge_mw     : MW charged from grid each hour
        - discharge_mw  : MW discharged to grid each hour
        - soc_mwh       : Battery state of charge at start of each hour (MWh)
        - cost_usd      : Net cost of each hour's operation in dollars
                          (negative values indicate revenue)
"""

import pulp
import pandas as pd
import warnings
from battery import BatteryConfig
from metrics import total_cost

def solve_battery_dispatch(prices: pd.Series, battery: BatteryConfig) -> pd.DataFrame:
    """
    Solves the battery dispatch LP for a given price series and battery configuration.
    """
    
    T = len(prices)
    hours = range(T)

    prob = pulp.LpProblem("battery_dispatch", pulp.LpMinimize)
    charge = pulp.LpVariable.dicts("c", hours, lowBound=0, upBound=battery.max_power_mw)
    discharge = pulp.LpVariable.dicts("d", hours, lowBound=0, upBound=battery.max_power_mw)
    soc = pulp.LpVariable.dicts("soc", range(T+1), lowBound=battery.soc_min_mwh, upBound=battery.soc_max_mwh)

    prob += pulp.lpSum(
        prices.iloc[t]*(1/battery.one_way_efficiency)*charge[t]
        - prices.iloc[t]*battery.one_way_efficiency*discharge[t]
        + battery.degradation_cost_per_mwh*(charge[t] + discharge[t])
        for t in hours)
        
    prob += soc[0] == battery.soc_initial_mwh
    prob += soc[T] == battery.soc_initial_mwh

    for t in hours:
        prob += soc[t+1] == soc[t] + charge[t] - discharge[t]

    prob.solve(pulp.PULP_CBC_CMD(msg=0))

    if pulp.value(prob.objective) is None:
        raise RuntimeError("Optimizer failed to find a solution. Check that prices are valid and battery parameters are reasonable.")

    charge_mw = [pulp.value(charge[t]) for t in hours]
    discharge_mw = [pulp.value(discharge[t]) for t in hours]
    soc_mwh = [pulp.value(soc[t]) for t in range(T+1)]

    cost_usd = [
        prices.iloc[t]*(1/battery.one_way_efficiency)*charge_mw[t]
        - prices.iloc[t]*battery.one_way_efficiency*discharge_mw[t]
        + battery.degradation_cost_per_mwh*(charge_mw[t] + discharge_mw[t])
        for t in hours
    ]

    results = pd.DataFrame({
        'charge_mw':    charge_mw,
        'discharge_mw': discharge_mw,
        'soc_mwh':      soc_mwh[:-1],
        'cost_usd':     cost_usd,
    })

    if ((results['charge_mw'] > 1e-6) & (results['discharge_mw'] > 1e-6)).any():
        warnings.warn("Simultaneous charge/discharge detected. LP relaxation may be causing a nonsensical solution.")

    return results

if __name__ == "__main__":
    import os
    import sys
    sys.path.append(os.path.dirname(__file__))
    
    from data_loader import load_sp15_prices
    
    print("Loading prices...")
    prices_df = load_sp15_prices()
    prices = prices_df['LMP'].reset_index(drop=True)
    
    print(f"Loaded {len(prices)} hours of price data")
    print(f"Price range: ${prices.min():.2f} to ${prices.max():.2f} per MWh")
    print(f"Negative price hours: {(prices < 0).sum()}")
    
    battery = BatteryConfig()
    print(f"\n{battery}")
    
    print("\nSolving dispatch optimization...")
    results = solve_battery_dispatch(prices, battery)
    
    print("\nResults summary:")
    print(f"  Total cost:         ${total_cost(results):,.2f}")
    print(f"  Total charged:      {results['charge_mw'].sum():,.1f} MWh")
    print(f"  Total discharged:   {results['discharge_mw'].sum():,.1f} MWh")
    print(f"  Avg daily cycles:   {results['charge_mw'].sum() / battery.soc_range_mwh / 365:.2f}")
    print(f"  Hours charging:     {(results['charge_mw'] > 0.01).sum()}")
    print(f"  Hours discharging:  {(results['discharge_mw'] > 0.01).sum()}")
    print(f"  Hours idle:         {((results['charge_mw'] <= 0.01) & (results['discharge_mw'] <= 0.01)).sum()}")