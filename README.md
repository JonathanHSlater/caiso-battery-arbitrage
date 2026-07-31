## Introduction

This is a battery energy arbitrage simulator for the SP15 Hub in the CAISO market. Using an arbitrage linear program and 2025 locational marginal pricing (LMP) data, the application calculates the revenue (or cost) of a given battery. The project also includes a very basic benchmark battery that charges and discharges on a locked schedule. The project is easily accessible through the streamlit dashboard linked below.

I created this project to begin immersing myself into the world of electrical engineering and power systems. I am (as of July 2026) an incoming high school senior looking to study power systems in college. Seeing as this is my first foray into electrical engineering, this is a very stripped down and simplified project. Later in this document I will list some of the simple limitations of this project.

For a more detailed explanation on this project, see `methodology.md`.

## Dashboard

### [View the live dashboard](https://jonathan-slater-caiso-battery-arbitrage.streamlit.app/)

The benchmark and optimizer are easily accessible through a dashboard made with streamlit. It allows you to create a custom battery configuration and view figures of interest to the SP15 market and battery performance.

![](data/dashboard_view_1.png)
![](data/dashboard_view_2.png)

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

## How It Works

At its core, the project is based on a linear program from Wang & Zhang (2020) with some modifications (see methodology.md). This linear program is referred to as the 'optimizer' throughout the project.

$$
\min \quad \sum_{t=1}^{T} \left[ p_t \left( \frac{1}{\eta} c_t - \eta \, d_t \right) + \delta \, (c_t + d_t) \right] \tag{LP}
$$

$$
\text{subject to} \quad SOC_{t+1} = SOC_t + c_t - d_t, \quad \forall t \in \mathcal{T} \tag{1}
$$

$$
SOC_0 = SOC_T = SOC_{\text{init}} \tag{2}
$$

$$
SOC_{\min} \le SOC_t \le SOC_{\max}, \quad \forall t \in \mathcal{T} \tag{3}
$$

$$
0 \le c_t \le C_{\max}, \quad \forall t \in \mathcal{T} \tag{4}
$$

$$
0 \le d_t \le D_{\max}, \quad \forall t \in \mathcal{T} \tag{5}
$$

$$
\text{variables:} \quad c_t, \, d_t, \, SOC_t, \quad \forall t \in \mathcal{T}
$$

The above attempts to charge the battery when prices are low and discharge when prices are high.

For modeling purposes, the optimizer is constrained to beginning and ending the year at a certain SOC percentage (50% for the default, though this is customizable).

The project also includes a basic benchmark to compare the two prices. The benchmark charges during the hours 8 AM to 5 PM and discharges during the hours 9 PM to 7 AM (the next day).

## Results

The default battery for the program is as follows (a detailed explanation of this setup can be found in `methodology.md`):

    Capacity: 400 MWh

    Max power: 100 MW

    Roundtrip efficiency: 94%

    SOC min: 20%

    SOC max: 80%

    SOC initial: 50%

    Degradation cost: $2.00/MWh

The results for this setup are as follows:

    Optimizer Total Revenue: $3,285,794.11

    Benchmark Total Revenue: $2,300,633.56

    Savings: $985,160.55 (42.82%)

    Optimizer Weighted Avg. Charge Price: $14.50/MWh
    
    Benchmark Weighted Avg. Charge Price: $12.87/MWh

    Optimizer Weighted Avg. Discharge Price: $51.20/MWh

    Benchmark Weighted Avg. Discharge Price: $44.91/MWh

## How To Run

Requires Python 3.12.

First, install all requirements.

```pip install -r requirements.txt```

Then, simply run the streamlit.

```streamlit run src/dashboard.py```

Alternatively, you can also use the public streamlit dashboard linked above.

## Limitations and Assumptions

The project has some important limitations when it comes to the real world accuracy of these numbers.

1. The project does not consider how buying or selling large amounts of energy will affect the LMP at any given moment.
2. The LP has perfect foresight into the LMP across the year and at any given moment.
3. The project does not consider any revenue from ancillary services.
4. The prices exclusively come from 2025, meaning that as the energy landscape changes, the prices will become less realistic.
5. There are no limits on cycles.
6. The battery settings are loosely based off of AES Alamitos Energy Storage in Long Beach, CA, but information on their battery settings beyond max power and capacity are not available online, so assumptions have been made (see `methodology.md` for a further explanation).
7. It is assumed that $\sqrt{\eta_{\text{RT}}} = \eta_c = \eta_d$ (charge efficiency = discharge efficiency = the square root of round-trip efficiency).
8. Battery degradation cost is modeled as flat and linear.


## Citations and Dependencies

### Citations

1. **Wang, H. & Zhang, B.** (2020). *Energy Storage Arbitrage in Real-Time Markets via Reinforcement Learning*. arXiv:1711.03127.
   Source for the LP objective structure, energy balance constraint, and box constraints (Eq. 1–4 in their AMP formulation).

2. **Xu, B., Zhao, J., Zheng, T., Litvinov, E., & Kirschen, D. S.** (2017). *Factoring the Cycle Aging Cost of Batteries Participating in Electricity Markets*. arXiv:1707.04567.
   Source for the $2/MWh degradation cost figure (cited within their literature review from the Sandia Electricity Storage Handbook and Zakeri et al.).

3. **Telaretti, E., Ippolito, M., & Dusonchet, L.** (2016). *A Simple Operating Strategy of Small-Scale Battery Energy Storages for Energy Arbitrage under Dynamic Pricing Tariffs*. Energies, 9(1), 12.
   Source for the SOC boundary condition (battery returns to its initial SOC each cycle), though this paper uses this constraint for separate reasons than this LP.

4. **Grimaldi, A., Minuto, F. D., Brouwer, J., & Lanzini, A.** (2024). *Profitability of energy arbitrage net profit for grid-scale battery energy storage considering dynamic efficiency and degradation using a linear, mixed-integer linear, and mixed-integer non-linear optimization approach*. Journal of Energy Storage, 95, 112380.
   Reference for 50% initial SOC convention.

5. **HOMER Energy.** *Battery Roundtrip Efficiency*. HOMER Pro 3.16 Documentation.
   Source for the symmetric efficiency-split convention: charge efficiency = discharge efficiency = √(round-trip efficiency).

6. **Xu, J., Li, H., Hua, S., & Wang, H.** (2025). *Experimental investigation of grid storage modes effect on aging of LiFePO4 battery modules*. Frontiers in Energy Research, 13, 1528691.
   Source for the 20%–80% SOC operating buffer.

7. **Colthorpe, A.** (2021, January 27). *AES switches on 400MWh California battery project alongside 'modernised' natural gas plant*. Energy-Storage.News.
   Source for the AES Alamitos facility specs (100 MW / 400 MWh in the SP15 zone).

8. **Tesla.** *Megapack 2 Datasheet* (Rev. 1.0, August 2021).
   Source for the 94% round-trip efficiency figure. Cited as a comparable number.

### Dependencies

Specific versions can be found in and easily installed with `requirements.txt`

    gridstatus to pull CAISO data.

    Pandas and Numpy for organizing data.

    Matplotlib and Plotly for graphing data.

    PuLP for the Linear Program.

    Streamlit for the dashboard.