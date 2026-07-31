import pandas as pd
from benchmark import run_benchmark
from metrics import total_cost
from metrics import weighted_avg_price

def savings(optimizer_results: pd.DataFrame, benchmark_results: pd.DataFrame) -> float:
    """
    Calculates how much the optimizer saves (or earns) compared to the benchmark.
    
    Parameters
    ----------
    optimizer_results : pd.DataFrame
        Hourly table of results from the optimizer.
    benchmark_results : pd.DataFrame
        Hourly table of results from the benchmark.

    Returns
    -------
    float
        Savings (or earnings) of the optimizer compared to the benchmark in dollars. Positive values indicate the cost of the optimizer is lower than the benchmark.
    """

    return total_cost(benchmark_results) - total_cost(optimizer_results)

def savings_percentage(optimizer_results: pd.DataFrame, benchmark_results: pd.DataFrame) -> float | None:
    """
    Calculates the percentage savings of the optimizer compared to the benchmark.

    Parameters
    ----------
    optimizer_results : pd.DataFrame
        Hourly table of results from the optimizer.
    benchmark_results : pd.DataFrame
        Hourly table of results from the benchmark.

    Returns
    -------
    float
        Percentage the optimizer saves compared to the benchmark. Positive values indicate the cost of the optimizer is lower than the benchmark.
    None
        Returns none if the benchmark cost is zero.
    """

    if abs(total_cost(benchmark_results)) < 1e-6:
        return None
    
    return ((savings(optimizer_results, benchmark_results))/abs(total_cost(benchmark_results))) * 100

def weighted_avg_price_spread(prices: pd.Series, optimizer_results: pd.DataFrame, benchmark_results: pd.DataFrame) -> dict[str, float]:
    """
    Shows a spread of the four weighted average prices of electricities in ($/MWh) for the optimizer and benchmark, both charging and discharging.
    
    Parameters
    ----------
    prices : pd.Series
        Hourly LMP prices in $/MWh, indexed 0 to T-1.
    optimizer_results : pd.DataFrame
        Hourly table of results from the optimizer.
    benchmark_results : pd.DataFrame
        Hourly table of results from the benchmark.

    Returns
    -------
    dict[str, float]
        optimizer_charge_price : Weighted average price of electricity the optimizer charged at in $/MWh.
        optimizer_discharge_price : Weighted average price of electricity the optimizer discharged at in $/MWh.
        benchmark_charge_price : Weighted average price of electricity the benchmark charged at in $/MWh.
        benchmark_discharge_price : Weighted average price of electricity the benchmark discharged at in $/MWh.
    """

    return {
        "optimizer_charge_price": weighted_avg_price(prices, optimizer_results['charge_mw']),
        "optimizer_discharge_price": weighted_avg_price(prices, optimizer_results['discharge_mw']),
        "benchmark_charge_price": weighted_avg_price(prices, benchmark_results['charge_mw']),
        "benchmark_discharge_price": weighted_avg_price(prices, benchmark_results['discharge_mw'])
    }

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
    
    from battery import BatteryConfig
    from optimizer import solve_battery_dispatch
    from benchmark import run_benchmark

    battery = BatteryConfig()
    print(f"\n{battery}")

    optimizer_results = solve_battery_dispatch(prices, battery)
    benchmark_results = run_benchmark(prices, battery)

    print(f"Optimizer total cost: ${total_cost(optimizer_results):,.2f}")
    print(f"Benchmark total cost: ${total_cost(benchmark_results):,.2f}")

    print(f"Optimizer savings: ${savings(optimizer_results, benchmark_results):,.2f}\n")
    print(f"Optimizer savings percentage: {savings_percentage(optimizer_results, benchmark_results):.2f}%\n")
    
    spreads = weighted_avg_price_spread(prices, optimizer_results, benchmark_results)
    print(f"Optimizer charge price:    ${spreads['optimizer_charge_price']:.2f}/MWh")
    print(f"Optimizer discharge price: ${spreads['optimizer_discharge_price']:.2f}/MWh")
    print(f"Benchmark charge price:    ${spreads['benchmark_charge_price']:.2f}/MWh")
    print(f"Benchmark discharge price: ${spreads['benchmark_discharge_price']:.2f}/MWh")

