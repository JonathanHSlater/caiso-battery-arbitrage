<div align="center">

# Battery Arbitrage on the Duck Curve

*A CAISO SP15 battery arbitrage model that captures midday production spikes for end of day energy demands.*

[![Open Dashboard](https://img.shields.io/badge/Dashboard-Live%20Demo-brightgreen?style=for-the-badge)](https://jonathan-slater-caiso-battery-arbitrage.streamlit.app/)
[![Methodology](https://img.shields.io/badge/Methodology-Technical%20Writeup-blue?style=for-the-badge)](methodology.md) 
[![How to Use](https://img.shields.io/badge/Dashboard-How%20to%20Use-orange?style=for-the-badge)](#how-to-use)

</div>

## Introduction

This project models a battery energy storage system's (BESS) energy arbitrage in the CAISO SP15 Hub region. That region contains a large amount of solar panels which leads to a large amount of energy production midday. Energy arbitrage allows batteries to economically purchase that energy midday when there is a lot of production but low demand and sell that energy when the sun is down, demand is high, and there is no solar production.

The project has two main components: a benchmark arbitrage battery that buys and sells energy at fixed times throughout the day and a optimized arbitrage battery that strategically buys and sells energy. It then compares the performance of those two strategies over 2025.

## How to Use

To access the dashboard, click the [`Dashboard - Live Demo` button above](https://jonathan-slater-caiso-battery-arbitrage.streamlit.app/). Alternatively, you can also run it locally following the instructions in [Running It Locally](#running-it-locally).

The dashboard has three major sections: the price metrics of the battery, the battery settings, and the daily activity of the battery.

### Metrics & Revenue Comparison

On the left side you can view the total revenue (or cost) of each arbitrage strategy. Hover over the (?) boxes on each title to learn more about a metric, or check [methodology.md](methodology.md) for the full picture. On the right, you can see how the two strategies compare over the year.

<p align="center">
  <img src="data/metrics_and_revenue_figure.png" alt="The metrics of the default battery and revenue comparison of the benchmark and optimizer strategies">
</p>

### Battery Settings

If you cannot see this menu, click the two arrows at the top left of the page.

The menu gives you a basic battery capacity slider and a list of additional settings under Advanced Parameters. The default capacity is based off of the Alamitos Energy Storage facility in Long Beach, California, but you can change it yourself. After adjusting a slider, click **Calculate** to see your new results.

#### ⚡ TRY IT — Compare 300 MWh vs 3,000 MWh

**Revenue scales tenfold.** One major constraint of this project is that it does not consider how the battery would impact the prices of the market. So, when you make a bigger battery, it simply just buys more energy. In the real world a bigger battery would have to change its strategy because it would significantly impact the market by buying and selling. Average charge and discharge prices stay the same, for the same reason.

#### ⚡ TRY IT — Raise degradation cost to its max ($15/MWh)

When the degradation cost is greater, charging and discharging becomes much more expensive, which forces the optimizer to be pickier with its trades. **The optimizer's average charge price goes negative.** Energy production midday in the CAISO region is so intense that producers actually pay people to take their energy, and the battery has to be picky with what it buys. **The benchmark's revenue drops over summer.** The midday prices it purchases at, while still the lowest of the day, are much higher than earlier in the year — so buying is no longer worth it.

<p align="center">
  <img src="data/battery_parameters_menu.png" alt="Battery parameters menu" width="250">
</p>

### Daily Activity Charts

At the bottom, you're given four charts and a date selection tool.

<p align="center">
  <img src="data/dashboard_view_2.png" alt="A view of the four figures at the bottom of the dashboard">
</p>

**Top left** shows the energy load of the SP15 region — most midday energy is provided by solar (the filled-in yellow part of the graph).<br>
**Bottom left** shows prices on that same day; the high solar load midday correlates with a large price dip, which can go negative.<br>
**Top right** shows how much of the battery is charged at a given time, with the red bounds marking the min and max state of charge.<br>
**Bottom right** maps battery activity onto that day's prices.

#### ⚡ TRY IT — March 15 vs August 22

**March 15** is a prime example of the duck curve. Prices are high in the morning, decrease radically during the day (even going negative), and rise again in the evening. **August 22** looks different — prices stay above zero and roughly flat all day, except for a noticeable spike in the evening caused by the end of solar production meeting hot summer demand. This day shows the optimizer's advantage clearly: it sells its stored energy when demand is high enough, rather than being forced to follow the benchmark's fixed schedule.

## Running It Locally

Requires Python 3.12.

**1. Clone the repo**

```bash
git clone https://github.com/<your-username>/<your-repo>.git
cd <your-repo>
```

**2. (Recommended) Create a virtual environment**

```bash
python -m venv venv
venv\Scripts\activate
```
*PowerShell: `venv\Scripts\Activate.ps1`. macOS/Linux: `source venv/bin/activate`.)*

**3. Install dependencies**

```bash
pip install -r requirements.txt
```

**4. Run the dashboard**

```bash
streamlit run src\dashboard.py
```

**First run note:** You may need to load in data from the year if not already cached in data/. This may take a few moments.

Alternatively, skip local setup entirely and use the [public dashboard](https://jonathan-slater-caiso-battery-arbitrage.streamlit.app/).

## File Overview

| File | Purpose |
|---|---|
| `src/battery.py` | Defines `BatteryConfig` — physical and economic parameters of the battery (capacity, power limits, round-trip efficiency, SOC bounds, degradation cost) plus derived properties (one-way efficiency, SOC bounds in MWh). |
| `src/data_loader.py` | Fetches SP15 day-ahead LMP prices, CAISO system load, and fuel mix data via the `gridstatus` API, with local CSV caching and retry logic. Resamples 5-minute load/fuel data to hourly. |
| `src/optimizer.py` | The core LP. Uses PuLP to solve for the cost-minimizing charge/discharge schedule over the year, given prices and a `BatteryConfig`. |
| `src/benchmark.py` | A naive rule-based dispatch strategy used as the point of comparison for the optimizer. |
| `src/metrics.py` | Shared calculations used by both strategies (total cost and weighted average charge/discharge price).|
| `src/compare.py` | Computes head-to-head comparison metrics: savings, savings percentage, and price spreads. |
| `src/visualize.py` | Generates static matplotlib charts (annual prices, single-day prices, duck curve, dispatch comparison, revenue comparison). |
| `src/dashboard.py` | The interactive Streamlit app (battery config sliders, live metrics, and charts). |
| `src/dashboard_helpers.py` | Builds the Plotly figures used in the dashboard. |
| `data/` | Cached CSVs (LMP prices, load, fuel mix) and saved chart images. Populated automatically on first run. |