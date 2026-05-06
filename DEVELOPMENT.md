# Development Guide

## Project Architecture

### Module Responsibilities

#### `config.py`
- Centralized configuration management
- Environment variable handling
- Constants for trading and risk parameters

#### `data_loader.py`
- Yahoo Finance and Alpha Vantage integration
- Automatic caching with expiry management
- Multi-asset data loading
- DataFrame standardization

#### `indicators.py`
- Vectorized technical indicator implementations
- No explicit loops for performance
- NumPy-based computations
- Core indicators: SMA, EMA, RSI

#### `strategies.py`
- Abstract Strategy base class
- Concrete strategy implementations
- Signal generation (1: buy, -1: sell, 0: hold)
- StrategyFactory for strategy creation

#### `backtester.py`
- Core backtesting engine
- Position management (long-only)
- Trade tracking and execution
- Equity curve calculation
- Multi-strategy execution

#### `metrics.py`
- Independent metric calculation functions
- Vectorized operations
- Comprehensive financial metrics
- Portfolio performance analysis

#### `visualizer.py`
- Plotly-based interactive charts
- Multi-chart generation
- Comparison visualizations
- Automatic HTML export

## Code Style Guidelines

### Naming Conventions
- Functions: `snake_case`
- Classes: `PascalCase`
- Constants: `UPPER_SNAKE_CASE`
- Private methods: `_leading_underscore`

### Type Hints
Use type hints for public APIs:
```python
def calculate_indicators(df: pd.DataFrame, period: int = 20) -> pd.DataFrame:
    pass
```

### Docstrings
Use descriptive docstrings for functions:
```python
def rsi(prices: np.ndarray, period: int = 14) -> np.ndarray:
    """
    Calculate Relative Strength Index.
    
    Args:
        prices: Array of closing prices
        period: RSI calculation period (default: 14)
    
    Returns:
        Array of RSI values
    """
```

### Error Handling
Use meaningful error messages:
```python
if symbol not in data:
    raise ValueError(f"Symbol {symbol} not found in dataset")
```

## Adding New Indicators

1. Implement in `indicators.py` as a static method
2. Use NumPy operations (no loops)
3. Return array matching input length (pad with NaN for warm-up period)
4. Add to `TechnicalIndicators.calculate_indicators()` method
5. Update README with documentation

Example:
```python
@staticmethod
def macd(prices: np.ndarray, fast: int = 12, slow: int = 26) -> Tuple[np.ndarray, np.ndarray]:
    ema_fast = TechnicalIndicators.ema(prices, fast)
    ema_slow = TechnicalIndicators.ema(prices, slow)
    macd_line = ema_fast - ema_slow
    signal_line = TechnicalIndicators.ema(macd_line, 9)
    return macd_line, signal_line
```

## Adding New Strategies

1. Create class inheriting from `Strategy`
2. Implement `generate_signals()` method
3. Return NumPy array with signal values
4. Register in `StrategyFactory._strategies`
5. Update README with strategy documentation

Example:
```python
class MyStrategy(Strategy):
    def __init__(self):
        super().__init__("My Strategy Name")
    
    def generate_signals(self, df: pd.DataFrame) -> np.ndarray:
        signals = np.zeros(len(df))
        # Generate signals based on indicators
        return signals
```

## Performance Optimization

### Vectorization
Always prefer NumPy operations over loops:
```python
# Good
gains = np.where(deltas > 0, deltas, 0)

# Bad
gains = [d if d > 0 else 0 for d in deltas]
```

### Memory Usage
- Use `dtype` optimization for large arrays
- Avoid unnecessary DataFrame copies
- Use Parquet format for caching (compressed, faster than CSV)

### Computation
- Indicators calculated once per dataset
- Signals generated without redundant calculations
- Equity curve computed in single pass

## Testing

Run tests to validate functionality:
```bash
python test_example.py
```

For custom tests:
```python
from data_loader import DataLoader
from indicators import TechnicalIndicators
from backtester import Backtester

# Load data
df = DataLoader.load_from_yfinance("AAPL", "2023-01-01", "2023-12-31")

# Calculate indicators
df = TechnicalIndicators.calculate_indicators(df)

# Run backtest
backtester = Backtester()
result = backtester.run(df, strategy)

# Validate
assert result['metrics']['sharpe_ratio'] > 0
```

## Integration with Data Sources

### Yahoo Finance (via yfinance)
```python
df = DataLoader.load_from_yfinance("AAPL", "2023-01-01", "2023-12-31")
```

### Alpha Vantage
```python
# Set environment variable
export ALPHA_VANTAGE_KEY="your_key"

df = DataLoader.load_from_alpha_vantage("AAPL")
```

## Deployment Considerations

### Production Readiness
- Error handling for network failures
- Data validation and integrity checks
- Logging for debugging
- Configuration management
- Graceful degradation

### Scalability
- Use caching to reduce API calls
- Vectorized operations for speed
- Batch processing for multiple assets
- Async data loading (future enhancement)

## Troubleshooting

### Data Loading Issues
- Check API keys and network connectivity
- Verify symbol names (e.g., "AAPL" vs "aapl")
- Clear cache if data seems stale: `rm data/cache/*.parquet`

### Strategy Issues
- Ensure required indicators are calculated
- Verify signal values are [-1, 0, 1]
- Check DataFrame for NaN values in warm-up period

### Visualization Issues
- Ensure `notebooks/` directory exists
- Check Plotly installation: `pip install --upgrade plotly`
- Verify file permissions for HTML export

## Future Enhancements

- [ ] Monte Carlo simulation
- [ ] Parameter optimization framework
- [ ] Multi-timeframe analysis
- [ ] More technical indicators (MACD, Bollinger Bands, etc.)
- [ ] Position sizing strategies
- [ ] Risk management (stop-loss, take-profit)
- [ ] Real-time backtesting
- [ ] Live trading integration
- [ ] Machine learning strategy optimization
- [ ] API for strategy submission

## References

- Pandas Documentation: https://pandas.pydata.org/docs/
- NumPy Documentation: https://numpy.org/doc/
- Plotly Documentation: https://plotly.com/python/
- Technical Analysis Theory: https://en.wikipedia.org/wiki/Technical_analysis
- Quantitative Finance: https://en.wikipedia.org/wiki/Quantitative_finance

---

For questions or suggestions, please open an issue on GitHub.
