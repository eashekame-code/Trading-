import os
import json
import urllib.request
import pandas as pd
from datetime import datetime

def download_binance_btc_data(symbol="BTCUSDT", interval="1d", limit=1000):
    """
    Downloads historical candlestick (OHLCV) data for BTCUSDT from Binance's public API.
    No API key required.
    """
    print(f"Fetching historical daily data for {symbol}...")
    url = f"https://api.binance.com/api/v3/klines?symbol={symbol}&interval={interval}&limit={limit}"
    
    headers = {
        'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36'
    }
    
    try:
        req = urllib.request.Request(url, headers=headers)
        with urllib.request.urlopen(req) as response:
            data = json.loads(response.read().decode())
            
        # Binance kline response format:
        # [
        #   [
        #     1591286400000,      // Open time (ms)
        #     "9568.26000000",    // Open
        #     "9600.00000000",    // High
        #     "9450.00000000",    // Low
        #     "9518.15000000",    // Close
        #     "22915.22554000",   // Volume
        #     1591372799999,      // Close time
        #     ...
        #   ]
        # ]
        
        df = pd.DataFrame(data)
        # Keep only the columns we need: Open Time, Open, High, Low, Close, Volume
        df = df[[0, 1, 2, 3, 4, 5]]
        df.columns = ['Date', 'Open', 'High', 'Low', 'Close', 'Volume']
        
        # Convert Open Time millisecond timestamps to readable Dates (YYYY-MM-DD)
        df['Date'] = pd.to_datetime(df['Date'], unit='ms').dt.strftime('%Y-%m-%d')
        
        # Convert numeric columns from strings to floats
        for col in ['Open', 'High', 'Low', 'Close', 'Volume']:
            df[col] = df[col].astype(float)
            
        output_filename = "btc_historical_data.csv"
        df.to_csv(output_filename, index=False)
        print(f"Success! Saved {len(df)} daily candles to '{output_filename}'")
        print("\nFirst 5 rows of data:")
        print(df.head())
        
        print("\nHow to plug this into your Streamlit App:")
        print("1. Run this script locally to generate the CSV.")
        print("2. In your 'fibonacci_rsi_app.py', add a file uploader or direct path reader:")
        print("   e.g., loaded_df = pd.read_csv('btc_historical_data.csv')")
        
    except Exception as e:
        print(f"Error fetching data: {e}")
        print("Attempting backup source (Yahoo Finance)...")
        download_yahoo_btc_data()

def download_yahoo_btc_data():
    """
    Backup fetcher using Yahoo Finance CSV export.
    """
    # Current timestamp and timestamp for ~3 years ago
    end_ts = int(datetime.now().timestamp())
    start_ts = end_ts - (3 * 365 * 24 * 60 * 60) # ~3 years
    
    url = f"https://query1.finance.yahoo.com/v7/finance/download/BTC-USD?period1={start_ts}&period2={end_ts}&interval=1d&events=history"
    
    headers = {
        'User-Agent': 'Mozilla/5.0'
    }
    
    try:
        req = urllib.request.Request(url, headers=headers)
        with urllib.request.urlopen(req) as response:
            csv_data = response.read().decode('utf-8')
            
        with open("btc_historical_data.csv", "w") as f:
            f.write(csv_data)
            
        df = pd.read_csv("btc_historical_data.csv")
        # Format columns to match standard expected by the app
        df = df[['Date', 'Open', 'High', 'Low', 'Close', 'Volume']]
        df.to_csv("btc_historical_data.csv", index=False)
        
        print(f"Success! Backup saved {len(df)} daily candles to 'btc_historical_data.csv'")
        print(df.head())
    except Exception as e:
        print(f"Backup failed as well: {e}")
        print("Please check your internet connection and try running the script locally.")

if __name__ == "__main__":
    download_binance_btc_data()
