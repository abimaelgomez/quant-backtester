import pandas as pd
import numpy as np
import requests
from pathlib import Path
from datetime import datetime, timedelta
from typing import Optional, Dict, List
from config import CACHE_DIR, ENABLE_CACHE, CACHE_EXPIRY_DAYS, ALPHA_VANTAGE_KEY


class DataLoader:
    
    CACHE_DIR = CACHE_DIR
    CACHE_EXPIRY = timedelta(days=CACHE_EXPIRY_DAYS)
    
    @staticmethod
    def _get_cache_path(symbol: str, source: str) -> Path:
        return DataLoader.CACHE_DIR / f"{symbol}_{source}.parquet"
    
    @staticmethod
    def _is_cache_valid(cache_path: Path) -> bool:
        if not ENABLE_CACHE or not cache_path.exists():
            return False
        file_age = datetime.now() - datetime.fromtimestamp(cache_path.stat().st_mtime)
        return file_age < DataLoader.CACHE_EXPIRY
    
    @staticmethod
    def load_from_yfinance(symbol: str, start_date: str, end_date: str) -> pd.DataFrame:
        import yfinance as yf
        
        cache_path = DataLoader._get_cache_path(symbol, "yfinance")
        
        if DataLoader._is_cache_valid(cache_path):
            return pd.read_parquet(cache_path)
        
        df = yf.download(symbol, start=start_date, end=end_date, progress=False)
        
        # Lidar com diferentes formatos retornados por yfinance
        if isinstance(df, tuple):
            df = df[0]
        
        df = df.reset_index()
        
        # FIX CORRETO: Analisar MultiIndex e pegar o nível correto
        if isinstance(df.columns, pd.MultiIndex):
            nivel0 = df.columns.get_level_values(0).tolist()
            nivel1 = df.columns.get_level_values(1).tolist()
            
            # Se nível 0 é vazio ou repetido, usar nível 1
            if all(x == '' or x == symbol for x in nivel0):
                df.columns = nivel1
            else:
                df.columns = nivel0
        
        # Converter para lista para remover espaços e lowercase
        df.columns = [str(col).lower().replace(' ', '') for col in df.columns]
        
        # Renomear 'adjclose' para 'close'
        if 'adjclose' in df.columns:
            df = df.rename(columns={'adjclose': 'close'})
        
        # Garantir que temos 'close'
        if 'close' not in df.columns:
            raise ValueError(f"ERRO: Coluna 'close' não encontrada. Disponíveis: {df.columns.tolist()}")
        
        if ENABLE_CACHE:
            df.to_parquet(cache_path, index=False)
        
        return df
    
    @staticmethod
    def load_from_alpha_vantage(symbol: str, outputsize: str = "full") -> pd.DataFrame:
        cache_path = DataLoader._get_cache_path(symbol, "alphavantage")
        
        if DataLoader._is_cache_valid(cache_path):
            return pd.read_parquet(cache_path)
        
        url = "https://www.alphavantage.co/query"
        params = {
            "function": "TIME_SERIES_DAILY",
            "symbol": symbol,
            "outputsize": outputsize,
            "apikey": ALPHA_VANTAGE_KEY
        }
        
        response = requests.get(url, params=params, timeout=10)
        response.raise_for_status()
        data = response.json()
        
        if "Time Series (Daily)" not in data:
            raise ValueError(f"Unable to fetch data for {symbol}. Check API key and symbol.")
        
        time_series = data["Time Series (Daily)"]
        records = []
        
        for date_str, ohlc in time_series.items():
            records.append({
                "date": pd.to_datetime(date_str),
                "open": float(ohlc["1. open"]),
                "high": float(ohlc["2. high"]),
                "low": float(ohlc["3. low"]),
                "close": float(ohlc["4. close"]),
                "volume": int(ohlc["5. volume"])
            })
        
        df = pd.DataFrame(records).sort_values("date").reset_index(drop=True)
        
        if ENABLE_CACHE:
            df.to_parquet(cache_path, index=False)
        
        return df
    
    @staticmethod
    def load_multiple_assets(symbols: List[str], start_date: str, end_date: str, 
                            source: str = "yfinance") -> Dict[str, pd.DataFrame]:
        data = {}
        loader = DataLoader.load_from_yfinance if source == "yfinance" else DataLoader.load_from_alpha_vantage
        
        for symbol in symbols:
            try:
                if source == "yfinance":
                    data[symbol] = loader(symbol, start_date, end_date)
                else:
                    data[symbol] = loader(symbol)
            except Exception as e:
                print(f"Error loading {symbol}: {e}")
        
        return data
    
    @staticmethod
    def prepare_dataframe(df: pd.DataFrame) -> pd.DataFrame:
        df = df.copy()
        df.columns = [col.lower() for col in df.columns]
        
        if "date" not in df.columns and "datetime" in df.columns:
            df["date"] = df["datetime"]
        
        if "date" in df.columns:
            df["date"] = pd.to_datetime(df["date"])
            df = df.sort_values("date").reset_index(drop=True)
        
        required_cols = ["open", "high", "low", "close", "volume"]
        for col in required_cols:
            if col not in df.columns:
                raise ValueError(f"Missing required column: {col}")
        
        return df
