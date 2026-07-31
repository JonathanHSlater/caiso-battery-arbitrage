"""
Calculates the metrics of the optimizer and benchmark.
"""

import pandas as pd

def total_cost(results: pd.DataFrame) -> float:
    """
    Sums up the cost column of the DataFrame given to it to find the total cost of the battery operation.
    
    Parameters
    ----------
    results : pd.DataFrame
        Hourly table of results from battery operation.

    Returns
    -------
    float
        Total cost of battery operation in dollars. A negative value shows revenue.
    """

    return results['cost_usd'].sum()

def weighted_avg_price(prices: pd.Series, mw_series: pd.Series) -> float | None:
    """
    Calculates the weighted average price of electricity based on the battery operation.

    Parameters
    ----------
    prices : pd.Series
        Hourly LMP prices in $/MWh, indexed 0 to T-1.
    mw_series : pd.Series
        Hourly series of battery power charge/discharge in MW.

    Returns
    -------
    float
        Weighted average price of electricity in $/MWh.
    None
        Returns none if the mw_series sums to zero.
    """

    if abs(mw_series.sum()) < 1e-6:
        return None
    
    return (prices * mw_series).sum() / (mw_series).sum()