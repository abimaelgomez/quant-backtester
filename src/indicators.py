import numpy as np
import pandas as pd
from typing import Tuple


class TechnicalIndicators:
    
    @staticmethod
    def sma(prices: np.ndarray, period: int) -> np.ndarray:
        """Simple Moving Average - vectorized"""
        if period <= 0:
            raise ValueError("period must be greater than zero")
        if len(prices) < period:
            return np.full(len(prices), np.nan)
        sma_values = np.convolve(prices, np.ones(period) / period, mode="valid")
        return np.concatenate([np.full(period - 1, np.nan), sma_values])
    
    @staticmethod
    def ema(prices: np.ndarray, period: int) -> np.ndarray:
        """Exponential Moving Average - vectorized"""
        if period <= 0:
            raise ValueError("period must be greater than zero")
        ema_values = np.empty(len(prices))
        ema_values[:] = np.nan
        if len(prices) < period:
            return ema_values
        
        multiplier = 2.0 / (period + 1)
        ema_values[period - 1] = np.mean(prices[:period])
        
        for i in range(period, len(prices)):
            ema_values[i] = prices[i] * multiplier + ema_values[i - 1] * (1 - multiplier)
        
        return ema_values
    
    @staticmethod
    def rsi(prices: np.ndarray, period: int = 14) -> np.ndarray:
        """Relative Strength Index - vectorized"""
        if period <= 0:
            raise ValueError("period must be greater than zero")
        if len(prices) <= period:
            return np.full(len(prices), np.nan)
        deltas = np.diff(prices)
        
        gains = np.where(deltas > 0, deltas, 0)
        losses = np.where(deltas < 0, -deltas, 0)
        
        avg_gain = np.convolve(gains, np.ones(period) / period, mode="valid")
        avg_loss = np.convolve(losses, np.ones(period) / period, mode="valid")
        
        with np.errstate(divide="ignore", invalid="ignore"):
            rs = avg_gain / avg_loss
            rsi_values = 100 - (100 / (1 + rs))
            rsi_values = np.where((avg_gain == 0) & (avg_loss == 0), 50, rsi_values)
        
        result = np.full(len(prices), np.nan)
        result[period:] = rsi_values
        
        return result
    
    @staticmethod
    def calculate_indicators(df: pd.DataFrame, sma_short: int = 20, 
                            sma_long: int = 50, rsi_period: int = 14) -> pd.DataFrame:
        """Calculate all indicators and add to dataframe"""
        df = df.copy()
        
        df["sma_short"] = TechnicalIndicators.sma(df["close"].values, sma_short)
        df["sma_long"] = TechnicalIndicators.sma(df["close"].values, sma_long)
        df["ema_short"] = TechnicalIndicators.ema(df["close"].values, sma_short)
        df["ema_long"] = TechnicalIndicators.ema(df["close"].values, sma_long)
        df["rsi"] = TechnicalIndicators.rsi(df["close"].values, rsi_period)
        
        return df
