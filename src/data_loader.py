import pandas as pd
import gridstatus
import time
import os

SP15_HUB = "TH_SP15_GEN-APND"
LMP_CACHE_PATH = os.path.join(os.path.dirname(__file__), '..', 'data', 'sp15_lmp_2025.csv')
FUEL_MIX_CACHE_PATH = os.path.join(os.path.dirname(__file__), '..', 'data', 'caiso_fuel_mix_2025.csv')
SYSTEM_LOAD_CACHE_PATH = os.path.join(os.path.dirname(__file__), '..', 'data', 'caiso_load_2025.csv')

months = [
        ("2025-01-01", "2025-02-01"),
        ("2025-02-01", "2025-03-01"),
        ("2025-03-01", "2025-04-01"),
        ("2025-04-01", "2025-05-01"),
        ("2025-05-01", "2025-06-01"),
        ("2025-06-01", "2025-07-01"),
        ("2025-07-01", "2025-08-01"),
        ("2025-08-01", "2025-09-01"),
        ("2025-09-01", "2025-10-01"),
        ("2025-10-01", "2025-11-01"),
        ("2025-11-01", "2025-12-01"),
        ("2025-12-01", "2026-01-01"),
    ]

def fetch_with_retry(fetch_fn, max_retries=10, wait_seconds=10):
    """
    Fetches information from a given function with retries in case of failure. Built for gridstatus CAISO API calls which often fail.
    """
    for attempt in range(max_retries):
        try:
            df = fetch_fn()
            if df is not None and len(df) >0:
                return df
        except Exception as e:
            print(f"Attempt {attempt+1} failed: {e}")
        print(f" Retrying in {wait_seconds} seconds... ")
        time.sleep(wait_seconds)
    return None

def fetch_sp15_prices():
    """
    Fetches SP15 LMP prices from the CAISO API through gridstatus from the defined months. Uses fetch_with_retry mechanism in case of API failures.
    """
    caiso = gridstatus.CAISO()
    chunks = []
    failed = []

    for start, end in months:
        print(f"Fetching prices from {start} to {end}...")
        df = fetch_with_retry(lambda: caiso.get_lmp(start=start, end=end, market="DAY_AHEAD_HOURLY", locations=[SP15_HUB]))
        if df is not None:
            chunks.append(df)
            print(f" Got {len(df)} rows")
        else:
            print(f" Failed after all retries: {start} to {end}")
            failed.append((start, end))

    if failed:
        print(f"\nWarning: {len(failed)} months failed completely: {failed}")

    prices = pd.concat(chunks, ignore_index=True)
    print(f"\nTotal rows fetched: {len(prices)}")
    return prices

def fetch_system_load():
    """
    Fetches total system load data from the CAISO API through gridstatus from the defined months. Uses fetch_with_retry mechanism in case of API failures.
    """
    caiso = gridstatus.CAISO()
    chunks = []
    failed = []

    for start, end in months:
        print(f"Fetching system load from {start} to {end}...")
        df = fetch_with_retry(lambda: caiso.get_load(start=start, end=end))
        if df is not None:
            chunks.append(df)
            print(f" Got {len(df)} rows")
        else:
            print(f" Failed after all retries: {start} to {end}")
            failed.append((start, end))

    if failed:
        print(f"\nWarning: {len(failed)} months failed completely: {failed}")

    load = pd.concat(chunks, ignore_index=True)
    print(f"\nTotal rows fetched: {len(load)}")
    return load

def fetch_fuel_mix():
    """
    Fetches fuel mix data from the CAISO API through gridstatus from the defined months. Uses fetch_with_retry mechanism in case of API failures.
    """
    caiso = gridstatus.CAISO()
    chunks = []
    failed = []

    for start, end in months:
        print(f"Fetching fuel mix from {start} to {end}...")
        df = fetch_with_retry(lambda: caiso.get_fuel_mix(start=start, end=end))
        if df is not None:
            chunks.append(df)
            print(f" Got {len(df)} rows")
        else:
            print(f" Failed after all retries: {start} to {end}")
            failed.append((start, end))

    if failed:
        print(f"\nWarning: {len(failed)} months failed completely: {failed}")

    fuel_mix = pd.concat(chunks, ignore_index=True)
    print(f"\nTotal rows fetched: {len(fuel_mix)}")
    return fuel_mix

def _resample_hourly(df, value_cols=None):
    "Averages 5 minute intervals to hourly values"

    df = df.set_index('Interval Start')

    if value_cols is None:
        value_cols = df.select_dtypes(include='number').columns.tolist()

    hourly = df[value_cols].resample('h').mean()
    return hourly.reset_index()

def load_sp15_prices():
    """
    Looks for cached csv of SP15 LMP prices. Uses fetch_sp15_prices if not found and caches it as a csv.
    
    Returns a DataFrame of hourly LMP prices in $/MWh with correct timezone (America/Los_Angeles).
    """
    if os.path.exists(LMP_CACHE_PATH):
        print(f"Loading cached data from {LMP_CACHE_PATH}")
        prices = pd.read_csv(LMP_CACHE_PATH)
        prices['Interval Start'] = pd.to_datetime(prices['Interval Start'], utc=True).dt.tz_convert('America/Los_Angeles')
        print(f"Loaded {len(prices)} rows from cache")
        return prices

    print("No cache found. Fetching from CAISO...")
    prices = fetch_sp15_prices()
    prices.to_csv(LMP_CACHE_PATH, index=False)
    print(f"Saved to {LMP_CACHE_PATH}")
    return prices

def load_fuel_mix():
    """
    Looks for cached csv of fuel mix data. Uses fetch_fuel_mix if not found and caches it as a csv.
    
    Returns a DataFrame of hourly fuel mix data with correct timezone (America/Los_Angeles).
    """
    if os.path.exists(FUEL_MIX_CACHE_PATH):
        print(f"Loading cached data from {FUEL_MIX_CACHE_PATH}")
        fuel_mix = pd.read_csv(FUEL_MIX_CACHE_PATH)
        fuel_mix['Interval Start'] = pd.to_datetime(fuel_mix['Interval Start'], utc=True).dt.tz_convert('America/Los_Angeles')
        print(f"Loaded {len(fuel_mix)} rows from cache")
    else:
        print("No cache found. Fetching from CAISO...")
        fuel_mix = fetch_fuel_mix()
        fuel_mix.to_csv(FUEL_MIX_CACHE_PATH, index=False)
        print(f"Saved to {FUEL_MIX_CACHE_PATH}")

    fuel_mix_hourly = _resample_hourly(fuel_mix)
    print(f"Resampled to {len(fuel_mix_hourly)} hourly rows")
    return fuel_mix_hourly

def load_system_load():
    """
    Looks for cached csv of system load data. Uses fetch_system_load if not found and caches it as a csv. Uses _resample_hourly to convert every 5 minutes data into hourly.
    
    Returns a DataFrame of hourly system load data with correct timezone (America/Los_Angeles).
    """
    if os.path.exists(SYSTEM_LOAD_CACHE_PATH):
        print(f"Loading cached data from {SYSTEM_LOAD_CACHE_PATH}")
        load = pd.read_csv(SYSTEM_LOAD_CACHE_PATH)
        load['Interval Start'] = pd.to_datetime(load['Interval Start'], utc=True).dt.tz_convert('America/Los_Angeles')
        print(f"Loaded {len(load)} rows from cache")
    else:
        print("No cache found. Fetching from CAISO...")
        load = fetch_system_load()
        load.to_csv(SYSTEM_LOAD_CACHE_PATH, index=False)
        print(f"Saved to {SYSTEM_LOAD_CACHE_PATH}")

    load_hourly = _resample_hourly(load)
    print(f"Resampled to {len(load_hourly)} hourly rows")
    return load_hourly

if __name__ == "__main__":
    prices = load_sp15_prices()
    print("\nFirst 5 rows:")
    print(prices.head())
    print(f"\nDate range: {prices['Interval Start'].min()} to {prices['Interval Start'].max()}")
    print(f"Missing hours: {8760 - len(prices)}")

    system_load = load_system_load()
    print("\nFirst 5 rows (system_load):")
    print(system_load.head())
    print(f"Missing hours: {8760 - len(system_load)}")

    fuel_mix = load_fuel_mix()
    print("\nFirst 5 rows (fuel mix):")
    print(fuel_mix.head())
    print(f"Missing hours: {8760 - len(fuel_mix)}")