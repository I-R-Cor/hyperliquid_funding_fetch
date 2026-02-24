import requests
import pandas as pd
import time
from datetime import datetime
import matplotlib.pyplot as plt
import os

BASE_URL = "https://api.hyperliquid.xyz/info"


def get_full_funding_history(coin, start_time_ms):
    """Pobiera pełną historię fundingu od podanej daty."""
    all_data = []
    current_start = start_time_ms

    print(f"--- Pobieranie fundingu dla {coin} ---")

    while True:
        payload = {
            "type": "fundingHistory",
            "coin": coin,
            "startTime": current_start
        }

        response = requests.post(BASE_URL, json=payload)
        data = response.json()

        if not data or not isinstance(data, list) or len(data) == 0:
            break

        all_data.extend(data)


        last_ts = data[-1]['time']

        print(f"Pobrano {len(all_data)} rekordów... (Ostatni: {pd.to_datetime(last_ts, unit='ms')})")


        if len(data) < 500:
            break

        current_start = last_ts + 1
        time.sleep(0.1)  # Ochrona przed Rate Limit

    df = pd.DataFrame(all_data)
    if not df.empty:
        df['time'] = pd.to_datetime(df['time'], unit='ms')
        df['fundingRate'] = pd.to_numeric(df['fundingRate'])
    return df


def get_full_candles(coin, interval, start_time_ms):
    """Pobiera pełną historię świec (cen) od podanej daty."""
    all_candles = []
    current_start = start_time_ms

    print(f"\n--- Pobieranie świec ({interval}) dla {coin} ---")

    while True:
        payload = {
            "type": "candleSnapshot",
            "req": {
                "coin": coin,
                "interval": interval,
                "startTime": current_start,
                # endTime domyślnie to "teraz"
            }
        }

        response = requests.post(BASE_URL, json=payload)
        data = response.json()

        if not data or len(data) == 0:
            break

        all_candles.extend(data)


        last_ts = data[-1]['t']

        print(f"Pobrano {len(all_candles)} świec... (Ostatnia: {pd.to_datetime(last_ts, unit='ms')})")

        if len(data) < 4999:
            break

        current_start = last_ts + 1
        time.sleep(0.1)

    df = pd.DataFrame(all_candles)
    if not df.empty:
        df['t'] = pd.to_datetime(df['t'], unit='ms')
        cols = ['o', 'h', 'l', 'c', 'v']
        df[cols] = df[cols].apply(pd.to_numeric)
        df.rename(columns={'t': 'timestamp', 'o': 'open', 'h': 'high', 'l': 'low', 'c': 'close', 'v': 'volume'},
                  inplace=True)
    return df



def make_funding_plot_with_ma(TICKER,df,moving_avgs):
    os.makedirs("HYPER_DATA", exist_ok=True)
    mean = df['fundingRate'].mean()
    for ma in moving_avgs:
        df[f'ma_{ma}'] = df['fundingRate'].rolling(window=ma).mean()

    plt.figure(figsize=(16, 8), dpi=150)
    plt.plot(df['time'], df['fundingRate'], label=f"Średnia: {mean:.6f}")
    for ma in moving_avgs:
        plt.plot(df['time'], df[f'ma_{ma}'], label=f"MA {ma}")
    plt.title(f"Funding Rate for {TICKER}")
    plt.legend()
    plt.savefig(rf"HYPER_DATA\{TICKER.replace(':','_')}_funding.png")
    plt.close()



if __name__ == "__main__":

    tickers = ["xyz:GOLD","xyz:SILVER","xyz:GOOGL","xyz:NVDA","xyz:EUR"]
    start_dt = int(datetime(2025, 9, 1).timestamp() * 1000)
    moving_avgs=[24, 48, 72]
    for TICKER in tickers:

        df_funding = get_full_funding_history(TICKER, start_dt)
        os.makedirs("HYPER_DATA", exist_ok=True)
        df_funding.to_csv(rf"HYPER_DATA\{TICKER.replace(':','_')}.csv", index=False)
        make_funding_plot_with_ma(TICKER, df_funding, moving_avgs)







