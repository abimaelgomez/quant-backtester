<div align="center">

# QuantBackTester

**Plataforma profissional de backtesting quantitativo com dashboard interativo**

[![Python](https://img.shields.io/badge/Python-3.8%2B-3776AB?style=for-the-badge&logo=python&logoColor=white)](https://www.python.org/)
[![Plotly](https://img.shields.io/badge/Plotly-5.14-3F4F75?style=for-the-badge&logo=plotly&logoColor=white)](https://plotly.com/)
[![Pandas](https://img.shields.io/badge/Pandas-2.0-150458?style=for-the-badge&logo=pandas&logoColor=white)](https://pandas.pydata.org/)
[![Chart.js](https://img.shields.io/badge/Chart.js-4.x-FF6384?style=for-the-badge&logo=chartdotjs&logoColor=white)](https://www.chartjs.org/)
[![License: MIT](https://img.shields.io/badge/License-MIT-22c55e?style=for-the-badge)](LICENSE)
[![yfinance](https://img.shields.io/badge/Data-yfinance-f59e0b?style=for-the-badge)](https://github.com/ranaroussi/yfinance)

> Selecione qualquer ativo financeiro via menu interativo no terminal, execute 4 estratégias quantitativas em paralelo e visualize os resultados em um dashboard HTML standalone — responsivo, sem servidor, sem configuração.

</div>

---

## Terminal — Execução do Backtesting

![Terminal backtesting](docs/python.gif)

> Execução completa via `python main.py` — download dos dados, cálculo de indicadores, backtesting das 4 estratégias, tabela de resultados com retorno, Sharpe, drawdown e Calmar, ranking por Sharpe Ratio e geração automática do dashboard

---

## Dashboard — Visão Desktop

![Dashboard principal desktop](docs/dashboard1.gif)

> Banner do ativo com preço atual e variação no período · KPIs de performance · gráfico principal de evolução do patrimônio com hover interativo e filtro por estratégia

---

![Dashboard gráficos Plotly desktop](docs/dashboard2.gif)

> Grid completo de gráficos Plotly — drawdown, preço com sinais de compra/venda e comparativos entre estratégias, todos com zoom e pan nativos

---

## Dashboard — Visão Mobile

<table>
<tr>
<td width="33%">

![Banner e filtros mobile](docs/menu_lateral_mobile.gif)

**Banner do ativo**
Ticker, preço atual, variação no período, datas e total de pregões

</td>
<td width="33%">

![KPIs e resumo mobile](docs/menu_mobile.gif)

**KPIs e Resumo**
Melhor retorno, Sharpe Médio, Maior Queda — rolagem vertical fluida

</td>
<td width="33%">

![Gráficos Chart.js mobile](docs/zoom_mobile.gif)

**Gráficos Chart.js**
Evolução do patrimônio com legendas e botão de expansão em tela cheia

</td>
</tr>
</table>

---

## Gráficos Interativos — Plotly

![Plotly mobile](docs/ploty_mobile.gif)

> Seção de Análise Detalhada no mobile — gráficos Plotly com zoom por arraste e reset por duplo toque

---

![Plotly desktop](docs/ploty.gif)

> Grid de gráficos Plotly no desktop — hover com tooltip, zoom por seleção, pan e reset nativo

---

## Funcionalidades

- **Menu interativo no terminal** — navegação por setas ↑↓, suporte a qualquer ticker do Yahoo Finance
- **Download automático** — dados OHLCV via yfinance com cache local em `.parquet`
- **4 estratégias em paralelo** — executadas sobre os mesmos dados históricos para comparação justa
- **Dashboard HTML standalone** — abre direto no navegador, sem servidor, sem dependências externas
- **Dois motores de gráficos** — Chart.js para o painel principal, Plotly para análise interativa detalhada
- **Totalmente responsivo** — layout adaptado para desktop e mobile com menu hambúrguer
- **Filtro por estratégia** — botões de filtro no dashboard para isolar cada curva
- **Seletor de período** — 1M, 3M, 6M, 1A no dashboard para recorte temporal
- **Modal de expansão** — cada gráfico pode ser aberto em tela cheia

---

## Estratégias

| Estratégia | Lógica | Parâmetros |
|---|---|---|
| **SMA Crossover** | Compra quando SMA curta cruza acima da longa, vende no cruzamento inverso | `short=20`, `long=50` |
| **EMA Crossover** | Igual ao SMA mas com médias exponenciais — mais reativo a movimentos recentes | `short=12`, `long=26` |
| **RSI Strategy** | Compra em sobrevenda (RSI < 30), vende em sobrecompra (RSI > 70) | `period=14`, `oversold=30`, `overbought=70` |
| **Buy and Hold** | Compra no primeiro pregão e mantém até o fim — referência passiva | — |

---

## Métricas Calculadas

| Métrica | Descrição |
|---|---|
| Retorno Total | Variação percentual acumulada do capital no período |
| Retorno Anualizado | Retorno projetado para 252 dias úteis de trading |
| Volatilidade | Desvio padrão anualizado dos retornos diários |
| Sharpe Ratio | Excesso de retorno por unidade de risco (risk-free: 4,5% a.a.) |
| Max Drawdown | Maior queda de pico a vale durante o período analisado |
| Calmar Ratio | Retorno anualizado dividido pelo max drawdown |
| Win Rate | Percentual de operações que fecharam no lucro |
| Profit Factor | Lucro bruto total dividido pelo prejuízo bruto total |
| Total de Trades | Número de operações completas simuladas |

---

## Instalação

**Pré-requisitos:** Python 3.8 ou superior

```bash
# 1. Clone o repositório
git clone https://github.com/seu-usuario/quant_backtester.git
cd quant_backtester

# 2. Crie e ative o ambiente virtual
python -m venv venv

# Windows
venv\Scripts\activate

# Linux / macOS
source venv/bin/activate

# 3. Instale as dependências
pip install -r requirements.txt
```

> `rich` e `readchar` são instalados automaticamente na primeira execução caso não estejam presentes.

---

## Como usar

```bash
python main.py
```

![Terminal rodando](docs/python.gif)

> Execução completa no terminal — navegação por setas, download dos dados, cálculo de indicadores e backtesting das 4 estratégias

Após selecionar o ativo, o terminal exibe os resultados completos:

![Resultados no terminal](docs/terminal-results.png)

> Tabela de resultados com retorno, Sharpe Ratio, Max Drawdown e Calmar por estratégia · Ranking final ordenado por Sharpe · Confirmação de geração do dashboard

O fluxo completo é:

1. Selecione o ativo no menu interativo com setas ↑↓ e Enter
2. O sistema baixa 12 meses de dados históricos do Yahoo Finance automaticamente
3. Calcula os indicadores técnicos (SMA, EMA, RSI) via NumPy vetorizado
4. Executa as 4 estratégias simultaneamente sobre os mesmos dados
5. Exibe a tabela de métricas e ranking por Sharpe Ratio no terminal
6. Gera `notebooks/dashboard.html` e abre no navegador automaticamente

---

## Tickers suportados

Qualquer símbolo válido do Yahoo Finance:

| Tipo | Exemplos |
|---|---|
| Ações US | `AAPL`, `MSFT`, `GOOGL`, `TSLA`, `NVDA`, `META`, `AMZN` |
| Ações BR | `PETR4.SA`, `VALE3.SA`, `ITUB4.SA`, `BBDC4.SA` |
| Cripto | `BTC-USD`, `ETH-USD`, `SOL-USD`, `BNB-USD` |
| ETFs | `SPY`, `QQQ`, `VTI`, `ARKK` |
| Forex | `EURUSD=X`, `USDBRL=X`, `GBPUSD=X` |

---

## Estrutura do projeto

```
quant_backtester/
├── main.py                  # Ponto de entrada — menu interativo no terminal
├── requirements.txt         # Dependências Python
├── docs/                    # Assets do README (GIFs e screenshots)
├── src/
│   ├── config.py            # Configurações globais e parâmetros de simulação
│   ├── data_loader.py       # Download de dados via yfinance + cache .parquet
│   ├── indicators.py        # Indicadores técnicos vetorizados: SMA, EMA, RSI
│   ├── strategies.py        # Implementação das 4 estratégias
│   ├── backtester.py        # Motor de backtesting com comissão e slippage
│   ├── metrics.py           # Sharpe, Calmar, drawdown, win rate...
│   ├── visualizer.py        # Geração de figuras Plotly
│   └── dashboard.py         # Gerador do dashboard HTML standalone
├── data/
│   └── cache/               # Cache de dados históricos (gerado automaticamente)
└── notebooks/
    └── dashboard.html       # Dashboard gerado (gerado automaticamente)
```

---

## Configuração

Edite `src/config.py` para personalizar os parâmetros de simulação:

```python
INITIAL_CAPITAL = 100000.0   # Capital inicial em USD
COMMISSION      = 0.001      # Comissão por trade (0,1%)
SLIPPAGE        = 0.0005     # Slippage por trade (0,05%)

ENABLE_CACHE       = True    # Cache de dados em disco
CACHE_EXPIRY_DAYS  = 7       # Validade do cache em dias

RISK_FREE_RATE        = 0.045  # Taxa livre de risco (4,5% a.a.)
TRADING_DAYS_PER_YEAR = 252    # Dias úteis por ano
```

---

## Uso programático

```python
import sys
from pathlib import Path
from datetime import datetime, timedelta

sys.path.insert(0, str(Path(__file__).parent / "src"))

from data_loader import DataLoader
from indicators import TechnicalIndicators
from strategies import StrategyFactory
from backtester import Backtester
from dashboard import DashboardGenerator

# Carregar dados
end   = datetime.now().date()
start = end - timedelta(days=365)
df = DataLoader.load_from_yfinance("BTC-USD", str(start), str(end))
df = TechnicalIndicators.calculate_indicators(df)
df = DataLoader.prepare_dataframe(df)

# Executar estratégias
strategies = [
    StrategyFactory.create("sma", short_period=20, long_period=50),
    StrategyFactory.create("ema", short_period=12, long_period=26),
    StrategyFactory.create("rsi", rsi_period=14),
    StrategyFactory.create("buy_and_hold"),
]
results = Backtester().run_multiple_strategies(df, strategies)

# Gerar dashboard
asset_info = {"ticker": "BTC-USD", "name": "Bitcoin"}
DashboardGenerator.generate_dashboard(results, asset_info=asset_info)
```

---

## Stack tecnológica

| Biblioteca | Versão | Uso |
|---|---|---|
| [yfinance](https://github.com/ranaroussi/yfinance) | 0.2.31 | Download de dados históricos do Yahoo Finance |
| [pandas](https://pandas.pydata.org/) | 2.0.2 | Manipulação de séries temporais OHLCV |
| [numpy](https://numpy.org/) | 1.24.3 | Cálculos vetorizados de indicadores e métricas |
| [plotly](https://plotly.com/python/) | 5.14.0 | Gráficos interativos com zoom, pan e hover |
| [Chart.js](https://www.chartjs.org/) | 4.x (CDN) | Gráficos do painel principal do dashboard |
| [rich](https://github.com/Textualize/rich) | ≥ 13.0 | Interface de terminal colorida e formatada |
| [readchar](https://github.com/magmax/python-readchar) | ≥ 4.0 | Navegação por setas no menu interativo |
| [python-dotenv](https://github.com/theskumar/python-dotenv) | 1.0.0 | Carregamento de variáveis de ambiente |

---

## Performance

| Etapa | Tempo estimado |
|---|---|
| Download de dados (yfinance) | 200–600 ms |
| Cálculo de indicadores | 10–30 ms |
| Backtesting por estratégia | 1–5 ms |
| Geração do dashboard HTML | 2–5 s |

---

## Limitações

- Período fixo de 12 meses com dados diários
- Execução ao preço de fechamento com slippage simplificado
- Sem gestão de posição fracionada ou alavancagem
- Liquidez de mercado não modelada

---

## Licença

Este projeto está licenciado sob a [MIT License](LICENSE).

> **Aviso:** este sistema é fornecido para fins educacionais e de pesquisa. Performance histórica não garante resultados futuros.

---

<div align="center">

**Versão 2.0.0** · Desenvolvido com Python · Dados via Yahoo Finance · Gráficos via Plotly + Chart.js

</div>
