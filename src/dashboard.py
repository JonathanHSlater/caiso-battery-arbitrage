import streamlit as st
import pandas as pd
import optimizer
import benchmark
import compare
import battery
import metrics
import data_loader
import warnings
from battery import BatteryConfig
import dashboard_helpers


battery = battery.BatteryConfig()

@st.cache_data
def get_prices():
    prices_df = data_loader.load_sp15_prices()
    prices = prices_df['LMP'].reset_index(drop=True)
    return prices, prices_df

@st.cache_data
def get_load():
    load = data_loader.load_system_load()
    return load

@st.cache_data
def get_fuel_mix():
    fuel_mix = data_loader.load_fuel_mix()
    return fuel_mix

@st.cache_data
def get_optimizer_results(prices, battery):
    with warnings.catch_warnings(record=True) as caught:
        warnings.simplefilter("always", category=UserWarning)
        results = optimizer.solve_battery_dispatch(prices, battery)
    return results, [str(w.message) for w in caught]

@st.cache_data
def get_benchmark_results(prices, battery):
    return benchmark.run_benchmark(prices, battery)

prices, prices_df = get_prices()
load = get_load()
fuel_mix = get_fuel_mix()

if "battery" not in st.session_state:
    default_battery = BatteryConfig()
    st.session_state["battery"] = default_battery
    st.session_state["optimizer_results"], st.session_state["optimizer_warnings"] = get_optimizer_results(prices, default_battery)
    st.session_state["benchmark_results"] = get_benchmark_results(prices, default_battery)

st.set_page_config(page_title="Battery Optimizer", layout="wide")

st.title('Battery Optimizer for the CAISO SP15 Market')

with st.sidebar:
    st.subheader('Battery Parameters')
    input_battery_capacity = st.slider("Battery Capacity (MWh)", min_value=50.0, max_value=3000.0, value=st.session_state["battery"].capacity_mwh, step=10.0)
    input_max_power = st.slider("Max Power (MW)", min_value=20.0, max_value=1000.0, value=st.session_state["battery"].max_power_mw, step=10.0)
    input_roundtrip_efficiency = st.slider("Roundtrip Efficiency (%)", min_value=1.0, max_value=99.0, value=st.session_state["battery"].roundtrip_efficiency*100, step=1.0)
    input_min_soc = st.slider("Minimum State of Charge (%)", min_value=1.0, max_value=99.0, value=st.session_state["battery"].soc_min_pct*100, step=1.0)
    input_initial_soc = st.slider("Initial State of Charge (%)", min_value=1.0, max_value=99.0, value=st.session_state["battery"].soc_initial_pct*100, step=1.0)
    input_max_soc = st.slider("Maximum State of Charge (%)", min_value=1.0, max_value=99.0, value=st.session_state["battery"].soc_max_pct*100, step=1.0)
    input_degradation_cost = st.slider("Degradation Cost ($/MWh)", min_value=0.5, max_value=15.0, value=st.session_state["battery"].degradation_cost_per_mwh, step=0.1)

    if st.button("Calculate"):
        if not (input_min_soc <= input_initial_soc <= input_max_soc):
            st.error("Minimum SOC must be ≤ Initial SOC must be ≤ Maximum SOC.")
        else:
            with st.spinner("Solving..."):
                st.session_state["battery"] = BatteryConfig(input_battery_capacity, input_max_power, input_roundtrip_efficiency/100.0, input_min_soc/100.0, input_max_soc/100.0, input_initial_soc/100.0, input_degradation_cost)
                st.session_state["optimizer_results"], st.session_state["optimizer_warnings"] = get_optimizer_results(prices, st.session_state["battery"])
                st.session_state["benchmark_results"] = get_benchmark_results(prices, st.session_state["battery"])

if st.session_state.get("optimizer_warnings"):
    st.warning(", ".join(st.session_state.get("optimizer_warnings")))

col_metrics, col_chart = st.columns([1, 3])

with col_metrics:
    with st.container(border=True):
        if metrics.total_cost(st.session_state['optimizer_results']) > 0:
            st.metric(label ="❌ Optimizer Total Cost", value = f"${metrics.total_cost(st.session_state['optimizer_results']):,.2f}")
        else:
            st.metric(label ="✅ Optimizer Total Revenue", value = f"${metrics.total_cost(st.session_state['optimizer_results'])*(-1):,.2f}")
        if metrics.total_cost(st.session_state['benchmark_results']) > 0:
            st.metric(label ="❌ Benchmark Total Cost", value = f"${metrics.total_cost(st.session_state['benchmark_results']):,.2f}")
        else:
            st.metric(label ="✅ Benchmark Total Revenue", value = f"${metrics.total_cost(st.session_state['benchmark_results'])*(-1):,.2f}")
        st.metric(label ="Savings", value = f"${compare.savings(st.session_state['optimizer_results'], st.session_state['benchmark_results']):,.2f} ({compare.savings_percentage(st.session_state['optimizer_results'], st.session_state['benchmark_results']):.2f}%)")
        spreads = compare.weighted_avg_price_spread(prices, st.session_state['optimizer_results'], st.session_state['benchmark_results'])
        st.metric(label ="Optimizer Charge Price", value = f"${spreads['optimizer_charge_price']:,.2f}/MWh")
        st.metric(label ="Benchmark Charge Price", value = f"${spreads['benchmark_charge_price']:,.2f}/MWh")
        st.metric(label ="Optimizer Discharge Price", value = f"${spreads['optimizer_discharge_price']:,.2f}/MWh")
        st.metric(label ="Benchmark Discharge Price", value = f"${spreads['benchmark_discharge_price']:,.2f}/MWh")

with col_chart:
    cost_comparison_fig = dashboard_helpers.build_cost_comparison_fig(st.session_state['optimizer_results'], st.session_state['benchmark_results'], prices_df)
    st.plotly_chart(cost_comparison_fig)
    annual_prices_fig = dashboard_helpers.build_annual_prices_fig(prices_df)
    st.plotly_chart(annual_prices_fig)

selected_date = st.date_input(
    "Select a date",
    value=pd.Timestamp("2025-03-15"),
    min_value=prices_df['Interval Start'].min().date(),
    max_value=prices_df['Interval Start'].max().date(),
)

col_duck_curve, col_dispatch = st.columns(2)

with col_duck_curve:
    duck_curve_fig = dashboard_helpers.build_duck_curve_fig(load, fuel_mix, prices_df, selected_date)
    st.plotly_chart(duck_curve_fig)

with col_dispatch:
    duck_curve_fig = dashboard_helpers.build_dispatch_comparison_fig(prices, st.session_state['optimizer_results'], st.session_state['benchmark_results'], prices_df, selected_date, st.session_state['battery'])
    st.plotly_chart(duck_curve_fig)