# methodology.md

## Table of Contents

1. [Introduction](#introduction)
2. [The Optimization Problem](#the-optimization-problem)
   - [The LP Objective](#the-lp-objective)
   - [Physical Constraints](#physical-constraints)
   - [Modeling Constraints](#modeling-constraints)
3. [Battery Physical Parameters](#battery-physical-parameters)
4. [The Benchmark Strategy](#the-benchmark-strategy)
5. [Results](#results)
6. [Data](#data)
7. [Additional Assumptions and Issues with the Model](#additional-assumptions-and-issues-with-the-model)
8. [Citations](#citations)

## Introduction

This document is to serve as an explanation on the design choices made for this project. For a briefer look at the project, its functions, and how to use it, please see `README.md`.

This project was made during my summer break going into senior year of high school. It is also my first venture into power systems, and so is nowhere near a perfect model or optimizer. It is an extremely basic and simplified program, but it served to teach me general principles on the subject that I expect to be very helpful throughout college. That being said, there are plenty of choices I had to make in order to keep the scope of this project reasonable. Throughout this document I will elaborate on any of interest.

This project is a basic energy arbitrage LP for the SP15 hub in CAISO. It also includes a basic benchmark to compare with the optimizer (AKA the LP), figures comparing the two battery operations and showcasing features of the market, and a dashboard. Information on using the dashboard can be found in the `README.md`.

## The Optimization Problem

The SP15 Hub in CAISO experiences an interesting phenomenon called the Duck Curve. Because of the heavy use of solar energy in the region, prices dip heavily midday and rise in the evening and in the morning. As demand for solar energy grows, a question presents itself: is it economic to store energy created during sunlight hours and to use it during non-sunlight hours?

![Two figures showcasing the how solar made up a sizeable portion of midday energy load and how prices dipped midday on March 15, 2025 in SP15.](data/duck_curve_2025-03-15.png)

Based off of Wang & Zhang (1), a basic LP problem was designed to minimize the cost of energy arbitrage on the market.

**The LP Objective**

$$
\min \quad \sum_{t=1}^{T} \left[ p_t \left( \frac{1}{\eta} c_t - \eta \, d_t \right) + \delta \, (c_t + d_t) \right]
$$

**Subject to:**

$$
\min \quad \sum_{t=1}^{T} \left[ p_t \left( \frac{1}{\eta} c_t - \eta \, d_t \right) + \delta \, (c_t + d_t) \right]
$$

$$
\text{subject to} \quad SOC_{t+1} = SOC_t + c_t - d_t, \quad \forall t \in \mathcal{T} \qquad (1)
$$

$$
SOC_0 = SOC_T = SOC_{\text{init}} \qquad (2)
$$

$$
SOC_{\min} \le SOC_t \le SOC_{\max}, \quad \forall t \in \mathcal{T} \qquad (3)
$$

$$
0 \le c_t \le C_{\max}, \quad \forall t \in \mathcal{T} \qquad (4)
$$

$$
0 \le d_t \le D_{\max}, \quad \forall t \in \mathcal{T} \qquad (5)
$$

$$
\text{variables:} \quad c_t, \, d_t, \, SOC_t, \quad \forall t \in \mathcal{T}
$$

### The LP Objective
The LP line seeks to minimize the sum of the prices (LMP) at each point in time throughout the year times the amount being charged by the battery (MW) over the one way efficiency minus the one way efficiency times the amount being discharged (MW) by the battery. Added onto this equation is the cost of the degradation of the battery (degradation cost per MWh times the charge and discharge).

The first half of this equation is an inverse of the equation given by Wang & Zhang. While their paper sought to maximize profits, this one seeks to minimize costs.

To improve the model, the LP also considers the degradation cost (though this number is linear and flat unlike how degradation works in the real world).

Another simplification is the modeling of charging and discharging efficiency. For this model, it is assumed that $\sqrt{\eta_{\text{RT}}} = \eta_c = \eta_d$ (that the square root of roundtrip efficiency is equal to charging efficiency which is equal to discharging efficiency). While $\sqrt{\eta_{\text{RT}}} = \eta_c*\eta_d$, they may not be symmetric. This modeling choice was made for the sake of simplicity and has precedent (being used in the HOMER program (5)).

This LP runs for all $T=8760$ hours of the year.

### Physical Constraints

Line 1 requires the SOC (state of charge) at hour $t+1$ to be equal to the SOC at hour $t$ plus whatever was charged at that hour and subtracted by whatever was discharged.

Line 4 requires that the amount charged in an hour be between zero and the maximum amount that could be charged (the max power of the battery).

Line 5 requires the opposite, that the amount discharged in an hour be between zero and the maximum amount that could be discharged (which is also the max power of the battery).

### Modeling Constraints

Other constraints had to be added for the sake of modeling.

Line 2 requires that the SOC at time $t=0$ equal some initial value given to it, which also must equal the SOC at time $t=T$. This provides the LP with a starting value and prohibits it from possibly cheating at the end of the year by draining down its SOC without ever having to buy back that energy.

Line 3 requires that the SOC at any time $t$ be between the minimum and maximum SOC given. This is to preserve the health of the battery.

## Battery Physical Parameters

While the configuration of the battery is easily customizable (especially through the dashboard), default parameters are given.

It is extremely difficult to find all the real world operating parameters of these batteries, so the default configuration is an amalgamation of a few different sources and batteries.

    Capacity: 400 MWh

    Max power: 100 MW


The capacity and max power of the default battery are based off of AES Alamitos Energy Storage (7) facility in Long Beach, CA (within the SP15 region of this project). 

    Roundtrip efficiency: 94%

The roundtrip efficiency is based off of the 4 hour configuration of the Tesla Megapack 2 (8) given by their datasheet.

    SOC min: 20%

    SOC max: 80%

The minimum and maximum state of charge of the battery comes from the recommendation by Xu, J., Li, H., Hua, S., & Wang, H. (6) in their 2025 paper.

    SOC initial: 50%

The 2024 paper by Grimaldi, A., Minuto, F. D., Brouwer, J., & Lanzini, A. (4) gives an example of an initial SOC of 50%.

    Degradation cost: $2.00/MWh

The degradation cost is given by a 2017 paper from Xu, B., Zhao, J., Zheng, T., Litvinov, E., & Kirschen, D. S. (2).

These are the battery configurations that will be used throughout the rest of this document unless stated. If you would like to test out your own battery configuration, feel free to use the dashboard linked in `README.md` or run it locally following the instructions in that document.

## The Benchmark Strategy

Provided by the program is a basic benchmark useful for comparing to the optimizer. Its strategy is very simple: charge during the hours 8 AM to 5 PM and discharge during the hours 9 PM to 7 AM (the next day).

This strategy is based off of the prices given by the duck curve.

![LMP prices on May 8th which showcase the Duck Curve](data/sp15_prices_single_day_2025-05-08.png)

To ensure a fair comparison, the model simulates the SOC at the end of the year being equal to its initial SOC (mirroring the modeling constraint on the optimizer). The battery is charged an amount (in $) for its deficit SOC or paid an amount for its excess SOC at the last hour of the year. This helps equalize the playing field of the two battery operation strategies.

## Results

Given this setup, the revenue of the optimizer is $3,285,794.11 vs $2,300,633.56: a savings of 42.82% or $985,160.55.

![The revenue comparison of the benchmark vs optimizer over 2025 which shows the revenue of the optimizer increase at a greater slope than the benchmark](data/revenue_comparison_annual.png)

An interesting situation is shown with weighted average spread of the charge and discharge prices of the two strategies.

The optimizer actually spends more on average for energy than the benchmark because it charges more. The benchmark only charges for 87,600 MWh vs the optimizer which charges for 107,080 MWh.

The optimizer does sell its energy for more than the benchmark at $51.20/MWh vs $44.91/MWh.

![](data/dispatch_comparison_2025-03-15.png)

In the real world, within the entire CAISO region, BESS across the state had an average annual revenue of $27.78/kW-year from IFM energy in 2025 (9). The optimizer made a revenue of $32.86/kW-year. This is a difference of $5.08/kW-year, or 18.3%. IFM is a fair analog for this optimizer, as both operate on hourly, day-ahead pricing, unlike FMM and RTD, which clear on much shorter 15-minute and 5-minute intervals, respectively. The battery earns no revenue from ancillary services.

## Data

As stated previously, this program is modeled after the SP15 hub in the CAISO market. Therefore, the energy market data used is from that region (or at least from the broader CAISO market).

The data is pulled within the `src/data_loader.py` file using the gridstatus API.

Because the CAISO API itself (which gridstatus uses to pull CAISO data) is sometimes unreliable, a mechanism has been created to fetch data from the API and retry a certain amount of times (defaulted as 10) until it is able to access all the data.

The LMP prices are given by the API hourly and for the SP15 region.

The system load and fuel mix are given for the entire CAISO region and within 5 minute intervals. `data_loader.py` resamples it to hourly increments.

This does create an issue because of time zone changes which leads to an empty hour for both load and fuel mix. This does not affect the calculation of the cost of the battery as it only uses the LMP prices and battery configuration.

To prevent constant reloading of data, system load, fuel mix, and LMP are cached in `data/`.

## Additional Assumptions and Issues with the Model

The model makes a variety of assumptions (most of which have been named) and also has a few issues with it.

1. The project does not consider how the presence of the battery on the market could affect prices. This could matter, especially when using large-scale batteries.

2. The LP has perfect foresight into the future, as it is given all 2025 data at once. A real-life operator does not have a perfect forecast of the year.

3. The revenue does not include any revenue from ancillary services or any other alternative revenue streams which could raise the revenue of the battery.

4. The battery only considers 2025 data. As more solar panels and BESS are built, these prices may change.

5. There are no limits on cycles. With the current configuration, the benchmark averages 1 daily cycle and the optimizer averages 1.22 daily cycles. Some operators may wish to operate their batteries with a different number of daily cycles.

6. In certain battery configurations, the battery may charge and discharge at the same time. In the real world this is physically impossible, and it only happens in extreme cases with the model, like with unrealistic battery configurations or incredibly low prices—though 2025 does not have any of these. You will be warned if your battery charges and discharges simultaneously.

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

9. **Modo Energy.** *ME BESS CAISO Index*, 2025 monthly IFM Energy revenue data. modoenergy.com/research.
   Source for the $27.78/kW-year real-world CAISO BESS day-ahead (IFM) arbitrage revenue figure used in the Results comparison.

### Dependencies

Specific versions can be found in and easily installed with `requirements.txt`

    gridstatus to pull CAISO data.

    Pandas and Numpy for organizing data.

    Matplotlib and Plotly for graphing data.

    PuLP for the Linear Program.

    Streamlit for the dashboard.