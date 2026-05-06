import numpy as np
import pandas as pd
from abc import ABC, abstractmethod
from typing import Tuple


class Strategy(ABC):
    
    def __init__(self, name: str):
        self.name = name
    
    @abstractmethod
    def generate_signals(self, df: pd.DataFrame) -> np.ndarray:
        """
        Returns signal array: 1 (buy), -1 (sell), 0 (hold)
        """
        pass


class SMAStrategy(Strategy):
    
    def __init__(self, short_period: int = 20, long_period: int = 50):
        super().__init__(f"SMA Crossover ({short_period}/{long_period})")
        self.short_period = short_period
        self.long_period = long_period
    
    def generate_signals(self, df: pd.DataFrame) -> np.ndarray:
        """
        Buy signal when short SMA crosses above long SMA.
        Sell signal when short SMA crosses below long SMA.
        """
        if "sma_short" not in df.columns or "sma_long" not in df.columns:
            raise ValueError("DataFrame must contain sma_short and sma_long columns")
        
        short_sma = df["sma_short"].values
        long_sma = df["sma_long"].values
        
        signals = np.zeros(len(df))
        
        above = short_sma > long_sma
        crosses_above = np.diff(above.astype(int)) == 1
        signals[1:][crosses_above] = 1
        
        crosses_below = np.diff(above.astype(int)) == -1
        signals[1:][crosses_below] = -1
        
        return signals


class RSIStrategy(Strategy):
    
    def __init__(self, rsi_period: int = 14, oversold: int = 30, overbought: int = 70):
        super().__init__(f"RSI Strategy (oversold={oversold}, overbought={overbought})")
        self.rsi_period = rsi_period
        self.oversold = oversold
        self.overbought = overbought
    
    def generate_signals(self, df: pd.DataFrame) -> np.ndarray:
        """
        Buy signal when RSI crosses above oversold level.
        Sell signal when RSI crosses below overbought level.
        """
        if "rsi" not in df.columns:
            raise ValueError("DataFrame must contain rsi column")
        
        rsi = df["rsi"].values
        signals = np.zeros(len(df))
        
        oversold_cross = (rsi > self.oversold) & (np.roll(rsi, 1) <= self.oversold)
        oversold_cross[0] = False
        signals[oversold_cross] = 1
        
        overbought_cross = (rsi < self.overbought) & (np.roll(rsi, 1) >= self.overbought)
        overbought_cross[0] = False
        signals[overbought_cross] = -1
        
        return signals


class BuyAndHoldStrategy(Strategy):
    
    def __init__(self):
        super().__init__("Buy and Hold")
    
    def generate_signals(self, df: pd.DataFrame) -> np.ndarray:
        """
        Buy at first available bar, hold forever.
        """
        signals = np.zeros(len(df))
        if len(signals) > 0:
            signals[0] = 1
        return signals


class EMAStrategy(Strategy):
    
    def __init__(self, short_period: int = 12, long_period: int = 26):
        super().__init__(f"EMA Crossover ({short_period}/{long_period})")
        self.short_period = short_period
        self.long_period = long_period
    
    def generate_signals(self, df: pd.DataFrame) -> np.ndarray:
        """
        Buy signal when short EMA crosses above long EMA.
        Sell signal when short EMA crosses below long EMA.
        """
        if "ema_short" not in df.columns or "ema_long" not in df.columns:
            raise ValueError("DataFrame must contain ema_short and ema_long columns")
        
        short_ema = df["ema_short"].values
        long_ema = df["ema_long"].values
        
        signals = np.zeros(len(df))
        
        above = short_ema > long_ema
        crosses_above = np.diff(above.astype(int)) == 1
        signals[1:][crosses_above] = 1
        
        crosses_below = np.diff(above.astype(int)) == -1
        signals[1:][crosses_below] = -1
        
        return signals


class StrategyFactory:
    
    _strategies = {
        "sma": SMAStrategy,
        "rsi": RSIStrategy,
        "buy_and_hold": BuyAndHoldStrategy,
        "ema": EMAStrategy
    }
    
    @classmethod
    def create(cls, strategy_name: str, **kwargs) -> Strategy:
        if strategy_name not in cls._strategies:
            raise ValueError(f"Unknown strategy: {strategy_name}")
        return cls._strategies[strategy_name](**kwargs)
    
    @classmethod
    def list_available(cls):
        return list(cls._strategies.keys())
