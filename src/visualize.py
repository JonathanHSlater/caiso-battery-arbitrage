import matplotlib

import battery
import data_loader
import optimizer
import benchmark
matplotlib.use('TkAgg')
import matplotlib.pyplot as plt
import pandas as pd

def plot_annual_prices(prices):
    fig, ax = plt.subplots(figsize=(14, 5))
    ax.plot(prices['Interval Start'], prices['LMP'], linewidth=0.5, color='steelblue', alpha=0.8)
    ax.set_title('CAISO SP15 Day-Ahead LMP Prices 2025', fontsize=14)
    ax.set_xlabel('Date')
    ax.set_ylabel('Price ($/MWh)')
    ax.axhline(y=0, color='red', linewidth=0.8, linestyle='--', alpha=0.7)
    ax.grid(True, alpha=0.3)

    fig.tight_layout()
    plt.savefig('data/sp15_prices_annual.png', dpi=300)
    print("Chart saved to data/sp15_prices_annual.png")
    plt.show()

def plot_single_day_prices(prices, date):
    day = prices[prices['Interval Start'].dt.date == pd.Timestamp(date).date()]

    fig, ax = plt.subplots(figsize=(14, 5))
    ax.plot(day['Interval Start'].dt.hour, day['LMP'], linewidth=0.5, color='steelblue', alpha=0.8)
    ax.set_title(f'CAISO SP15 Day-Ahead LMP Prices {date}', fontsize=14)
    ax.set_xlabel('Hour')
    ax.set_ylabel('Price ($/MWh)')
    ax.axhline(y=0, color='red', linewidth=0.8, linestyle='--', alpha=0.7)
    ax.grid(True, alpha=0.3)

    fig.tight_layout()
    plt.savefig(f'data/sp15_prices_single_day_{date}.png', dpi=300)
    print(f"Chart saved to data/sp15_prices_single_day_{date}.png")
    plt.show()

def plot_duck_curve(load, fuel_mix, prices, date):
    fuel_mix = fuel_mix[['Interval Start', 'Solar']]
    prices = prices[['Interval Start', 'LMP']]

    merged = load.merge(fuel_mix, on='Interval Start', how='inner').merge(prices, on='Interval Start', how='inner')
    day = merged[merged['Interval Start'].dt.date == pd.Timestamp(date).date()].copy()
    day = day.sort_values('Interval Start')
    
    day['Solar'] = day['Solar'].clip(lower=0) # Prevents negative solar values
    day['Net Load'] = day['Load'] - day['Solar']
    hours = day['Interval Start'].dt.hour

    fig, (ax1, ax2) = plt.subplots(2, 1, sharex=True, figsize=(14, 10))
    
    ax1.plot(hours, day['Load'], label='Raw Load', color='steelblue')
    ax1.plot(hours, day['Net Load'], label='Net Load (Raw Load - Solar)', color='darkorange')
    ax1.fill_between(hours, day['Load'], day['Net Load'], alpha=0.3, color='gold', label='Solar')
    ax1.legend()
    ax1.set_ylabel('Load (MW)')
    ax2.plot(hours, day['LMP'], color='steelblue')
    ax2.axhline(y=0, color='red', linewidth=0.8, linestyle='--', alpha=0.7)
    ax2.set_ylabel('Price ($/MWh)')
    ax2.set_xlabel('Hour')

    ax1.grid(True, alpha=0.3)
    ax2.grid(True, alpha=0.3)

    fig.suptitle(f'CAISO SP15 Duck Curve and Prices on {date}', fontsize=14)
    
    fig.tight_layout()
    plt.savefig(f'data/duck_curve_{date}.png', dpi=300)
    print(f"Chart saved to data/duck_curve_{date}.png")
    plt.show()

def plot_dispatch_comparison(prices, optimizer_results, benchmark_results, prices_df, date):
    mask  = prices_df['Interval Start'].dt.date == pd.Timestamp(date).date()
    day_positions = prices_df.index[mask]

    day_prices = prices.iloc[day_positions]
    day_prices_df = prices_df.iloc[day_positions]
    day_optimizer = optimizer_results.iloc[day_positions]
    day_benchmark = benchmark_results.iloc[day_positions]

    hours = day_prices_df['Interval Start'].dt.hour

    fig, (ax1, ax2) = plt.subplots(2, 1, sharex=True, figsize=(14, 10))

    ax1.plot(hours, day_optimizer['soc_mwh'], label='Optimizer SOC', color='steelblue')
    ax1.plot(hours, day_benchmark['soc_mwh'], label='Benchmark SOC', color='darkorange', linestyle='--')
    ax1.axhline(y=battery.soc_min_mwh, color='red', linewidth=0.8, linestyle=':', alpha=0.8)
    ax1.axhline(y=battery.soc_max_mwh, color='red', linewidth=0.8, linestyle=':', alpha=0.8)
    ax1.set_ylabel('State of Charge (MWh)')
    ax1.legend()

    ax2.plot(hours, day_prices, color='gray', alpha=0.4, linewidth=1)
    optimizer_active = (day_optimizer['charge_mw'] > 1e-6) | (day_optimizer['discharge_mw'] > 1e-6)
    benchmark_active = (day_benchmark['charge_mw'] > 1e-6) | (day_benchmark['discharge_mw'] > 1e-6)
    ax2.scatter(hours[optimizer_active], day_prices[optimizer_active] - 1, marker='o', color='steelblue', label='Optimizer Active', zorder=3)
    ax2.scatter(hours[benchmark_active], day_prices[benchmark_active] + 1, marker='^', color='darkorange', label='Benchmark Active', zorder=3)
    ax2.axhline(y=0, color='red', linewidth=0.8, linestyle='--', alpha=0.7)
    ax2.set_ylabel('Price ($/MWh)')
    ax2.set_xlabel('Hour')
    ax2.legend()

    ax1.grid(True, alpha=0.3)
    ax2.grid(True, alpha=0.3)

    fig.suptitle(f'Battery Dispatch Comparison on {date}', fontsize=14)
    
    fig.tight_layout()
    plt.savefig(f'data/dispatch_comparison_{date}.png', dpi=300)
    print(f"Chart saved to data/dispatch_comparison_{date}.png")
    plt.show()

def plot_cost_comparison(optimizer_results, benchmark_results, prices_df):
    optimizer_running_revenue = optimizer_results['cost_usd'].cumsum()*(-1.0)
    benchmark_running_revenue = benchmark_results['cost_usd'].cumsum()*(-1.0)
    
    fig, ax = plt.subplots(figsize=(14, 5))
    ax.plot(prices_df['Interval Start'], optimizer_running_revenue, color='steelblue', label = 'Optimizer')
    ax.plot(prices_df['Interval Start'], benchmark_running_revenue, color='darkorange', label = 'Benchmark')
    ax.set_title('Benchmark vs Optimizer Revenue 2025', fontsize=14)
    ax.axhline(y=0, color='red', linewidth=0.8, linestyle='--', alpha=0.7)
    ax.fill_between(prices_df['Interval Start'], optimizer_running_revenue, benchmark_running_revenue, alpha=0.3, color='gold', label='Savings')


    ax.set_xlabel('Date')
    ax.set_ylabel('Revenue ($)')
    ax.legend()

    ax.grid(True, alpha=0.3)

    final_savings = benchmark_running_revenue.iloc[-1] - optimizer_running_revenue.iloc[-1]
    ax.annotate(f'${final_savings:,.0f} savings', xy=(prices_df['Interval Start'].iloc[-1], optimizer_running_revenue.iloc[-1]), xytext=(10, 10), textcoords='offset points')

    fig.tight_layout()
    plt.savefig('data/revenue_comparison_annual.png', dpi=300)
    print("Chart saved to data/revenue_comparison_annual.png")
    plt.show()

if __name__ == "__main__":
    prices_df = data_loader.load_sp15_prices()
    plot_annual_prices(prices_df)
    plot_single_day_prices(prices_df, '2025-03-15')
    plot_single_day_prices(prices_df, '2025-05-08')

    load = data_loader.load_system_load()
    fuel_mix = data_loader.load_fuel_mix()
    plot_duck_curve(load, fuel_mix, prices_df, '2025-03-15')

    prices = prices_df['LMP'].reset_index(drop=True)
    battery = battery.BatteryConfig()
    optimizer_results = optimizer.solve_battery_dispatch(prices, battery)
    benchmark_results = benchmark.run_benchmark(prices, battery)
    plot_dispatch_comparison(prices, optimizer_results, benchmark_results, prices_df, '2025-03-15')

    plot_cost_comparison(optimizer_results, benchmark_results, prices_df)