import plotly.graph_objects as go
from plotly.subplots import make_subplots


def build_cost_comparison_fig(optimizer_results, benchmark_results, prices_df):

    optimizer_running_cost = optimizer_results['cost_usd'].cumsum()
    benchmark_running_cost = benchmark_results['cost_usd'].cumsum()
    
    fig = go.Figure()
    fig.add_hline(y=0, line=dict(color='red', width=0.8, dash='dash'))
    fig.add_trace(go.Scatter(x=prices_df['Interval Start'], y=optimizer_running_cost*(-1.0), mode='lines', name='Optimizer', line=dict(color='steelblue')))
    fig.add_trace(go.Scatter(x=prices_df['Interval Start'], y=benchmark_running_cost*(-1.0), mode='lines', name='Benchmark', line=dict(color='darkorange'), fill='tonexty', fillcolor='rgba(122,255,110,0.3)'))
    fig.update_layout(title='Benchmark vs Optimizer Revenue 2025', title_x=0.5, legend=dict(x=0.01, y=0.99), template='plotly_white', height = 600)
    fig.update_xaxes(title_text='Date', showgrid=True, gridwidth=.5, gridcolor='rgba(128,128,128,0.3)', dtick="M1", tickformat="%b %Y")
    fig.update_yaxes(title_text='Revenue ($)', showgrid=True, gridwidth=.5, gridcolor='rgba(128,128,128,0.3)', dtick=1000000)

    return fig

def build_annual_prices_fig(prices_df):
    fig = go.Figure()
    fig.add_trace(go.Scatter(x=prices_df['Interval Start'], y=prices_df['LMP'], mode='lines', name='Price', line=dict(color='steelblue', width=0.5)))
    fig.add_hline(y=0, line=dict(color='red', width=0.8, dash='dash'))
    fig.update_layout(title='CAISO SP15 Day-Ahead LMP Prices 2025', title_x=0.5, template='plotly_white')
    fig.update_xaxes(title_text='Date', showgrid=True, gridwidth=.5, gridcolor='rgba(128,128,128,0.3)', dtick="M1", tickformat="%b %Y")
    fig.update_yaxes(title_text='Price ($/MWh)', showgrid=True, gridwidth=.5, gridcolor='rgba(128,128,128,0.3)', dtick=20)

    return fig

def build_duck_curve_fig(load, fuel_mix, prices, date):
    fuel_mix = fuel_mix[['Interval Start', 'Solar']]
    prices = prices[['Interval Start', 'LMP']]

    merged = load.merge(fuel_mix, on='Interval Start', how='inner').merge(prices, on='Interval Start', how='inner')
    day = merged[merged['Interval Start'].dt.date == date].copy()
    day = day.sort_values('Interval Start')
    
    day['Solar'] = day['Solar'].clip(lower=0) # Prevents negative solar values
    day['Net Load'] = day['Load'] - day['Solar']
    hours = day['Interval Start'].dt.hour

    fig = make_subplots(rows=2, cols=1, shared_xaxes=True, row_heights=[0.5, 0.5], subplot_titles=(f'CAISO SP15 Duck Curve on {date}', f'CAISO SP15 LMP Prices on {date}'))
    
    fig.add_trace(go.Scatter(x=hours, y=day['Load'], mode='lines', name='Raw Load', line=dict(color='steelblue')), row=1, col=1)
    fig.add_trace(go.Scatter(x=hours, y=day['Net Load'], mode='lines', name='Net Load (Raw Load - Solar)', line=dict(color='darkorange'), fill='tonexty', fillcolor='rgba(255,215,0,0.3)'), row=1, col=1)
    
    fig.add_trace(go.Scatter(x=hours, y=day['LMP'], mode='lines', name='Price', line=dict(color='steelblue')), row=2, col=1)
    fig.add_hline(y=0, line=dict(color='red', width=0.8, dash='dash'), row=2, col=1)

    fig.update_xaxes(showgrid=True, gridwidth=.5, gridcolor='rgba(128,128,128,0.3)', row=1, col=1, dtick=4)
    fig.update_xaxes(title_text='Hour', showgrid=True, gridwidth=.5, gridcolor='rgba(128,128,128,0.3)', row=2, col=1, dtick=4)
    fig.update_yaxes(title_text='Load (MW)', showgrid=True, gridwidth=.5, gridcolor='rgba(128,128,128,0.3)', row=1, col=1, dtick=5000)
    fig.update_yaxes(title_text='Price ($/MWh)', showgrid=True, gridwidth=.5, gridcolor='rgba(128,128,128,0.3)', row=2, col=1, dtick=20)

    fig.update_layout(height=800)

    return fig

def build_dispatch_comparison_fig(prices, optimizer_results, benchmark_results, prices_df, date, battery):
    mask  = prices_df['Interval Start'].dt.date == date
    day_positions = prices_df.index[mask]
    
    day_prices = prices.iloc[day_positions]
    day_prices_df = prices_df.iloc[day_positions]
    day_optimizer = optimizer_results.iloc[day_positions]
    day_benchmark = benchmark_results.iloc[day_positions]
    optimizer_active = (day_optimizer['charge_mw'] > 1e-6) | (day_optimizer['discharge_mw'] > 1e-6)
    benchmark_active = (day_benchmark['charge_mw'] > 1e-6) | (day_benchmark['discharge_mw'] > 1e-6)

    hours = day_prices_df['Interval Start'].dt.hour

    fig = make_subplots(rows=2, cols=1, shared_xaxes=True, row_heights=[0.5, 0.5], subplot_titles=(f'Battery Dispatch Comparison on {date}', ''))
    
    fig.add_trace(go.Scatter(x=hours, y=day_optimizer['soc_mwh'], mode='lines', name='Optimizer SOC', line=dict(color='steelblue')), row=1, col=1)
    fig.add_trace(go.Scatter(x=hours, y=day_benchmark['soc_mwh'], mode='lines', name='Benchmark SOC', line=dict(color='darkorange', dash = 'dash')), row=1, col=1)
    fig.add_hline(y=battery.soc_min_mwh, line=dict(color='red', width=0.8, dash='dash'), row=1, col=1)
    fig.add_hline(y=battery.soc_max_mwh, line=dict(color='red', width=0.8, dash='dash'), row=1, col=1)

    fig.add_trace(go.Scatter(x=hours, y=day_prices, mode='lines', name='Price', line=dict(color='steelblue')), row=2, col=1)
    fig.add_trace(go.Scatter(x=hours[optimizer_active], y=day_prices[optimizer_active] - 1, mode='markers', name='Optimizer Active', marker=dict(color='steelblue', symbol='circle')), row=2, col=1)
    fig.add_trace(go.Scatter(x=hours[benchmark_active], y=day_prices[benchmark_active] + 1, mode='markers', name='Benchmark Active', marker=dict(color='darkorange', symbol='triangle-up')), row=2, col=1)
    fig.add_hline(y=0, line=dict(color='red', width=0.8, dash='dash'), row=2, col=1)

    fig.update_xaxes(showgrid=True, gridwidth=.5, gridcolor='rgba(128,128,128,0.3)', row=1, col=1, dtick =4)
    fig.update_xaxes(title_text='Hour', showgrid=True, gridwidth=.5, gridcolor='rgba(128,128,128,0.3)', row=2, col=1, dtick=4)
    fig.update_yaxes(title_text='State of Charge (MWh)', showgrid=True, gridwidth=.5, gridcolor='rgba(128,128,128,0.3)', row=1, col=1, dtick=50)
    fig.update_yaxes(title_text='Price ($/MWh)', showgrid=True, gridwidth=.5, gridcolor='rgba(128,128,128,0.3)', row=2, col=1, dtick=20)

    fig.update_layout(height=800)

    return fig