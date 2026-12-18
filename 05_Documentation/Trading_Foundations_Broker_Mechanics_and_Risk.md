# Trading Foundations, Broker Mechanics & Risk Mathematics

**Documentation scope:** General trading education and operational reference.  
**Last reviewed:** 2026-12-18  
**Applicability:** Forex/CFD trading concepts, with XAUUSD examples. Exact contract specifications, trading conditions and legal protections are broker-, entity-, account- and instrument-specific.

> **Important boundary:** This document explains market mechanics; it is not a broker endorsement, a trading signal, legal advice or a promise of profitability. PulseViper's research components must not be assumed to implement every formula described here. Implementation status is explicitly separated from educational coverage.


## Table of contents

- [1. What a broker does](#1-what-a-broker-does)
- [2. Broker execution models](#2-broker-execution-models)
- [3. Broker due diligence and safety checks](#3-broker-due-diligence-and-safety-checks)
- [4. Bid, ask, spread, points, pips and ticks](#4-bid-ask-spread-points-pips-and-ticks)
  - [Spread conversion](#spread-conversion)
  - [Spread cost](#spread-cost)
- [5. Commission, swap, slippage and total trading cost](#5-commission-swap-slippage-and-total-trading-cost)
  - [Commission example](#commission-example)
- [6. Position sizing and risk formulas](#6-position-sizing-and-risk-formulas)
  - [Risk budget](#risk-budget)
  - [General contract-based position size](#general-contract-based-position-size)
  - [Pip-value method](#pip-value-method)
  - [Stop-loss distance and monetary risk](#stop-loss-distance-and-monetary-risk)
  - [Risk/reward ratio](#riskreward-ratio)
  - [Expectancy](#expectancy)
  - [Break-even win rate](#break-even-win-rate)
  - [Drawdown](#drawdown)
  - [Leverage and margin](#leverage-and-margin)
- [7. Risk-management controls](#7-risk-management-controls)
- [8. Choosing a broker for scalping, intraday and swing trading](#8-choosing-a-broker-for-scalping-intraday-and-swing-trading)
  - [Broker comparison worksheet](#broker-comparison-worksheet)
- [9. Broker-aware backtesting and execution research](#9-broker-aware-backtesting-and-execution-research)
- [10. What this means for PulseViper](#10-what-this-means-for-pulseviper)
  - [10.1 Legacy RiskEngine](#101-legacy-riskengine)
  - [10.2 Broker metadata and execution-cost research](#102-broker-metadata-and-execution-cost-research)
  - [10.3 Evidence and tests](#103-evidence-and-tests)
- [11. Glossary](#11-glossary)
- [12. Reference sources for further study](#12-reference-sources-for-further-study)

## 1. What a broker does

A retail trading broker provides an account, trading platform connectivity, instrument specifications, pricing access and an execution route for client orders. Depending on the product and legal structure, the broker may act as principal/counterparty, route orders to liquidity providers or operate a hybrid model.

A broker is not the same thing as:
- **Liquidity provider:** a bank, non-bank market maker or other institution that streams prices or takes the other side of flow.
- **Trading platform:** software such as MT5 or cTrader used to view prices and submit orders.
- **Regulator:** a public authority supervising a particular legal entity and its regulated activities.
- **Introducing broker/affiliate:** an intermediary that refers clients and may receive compensation.

The brand name alone is not enough to establish who legally holds the account. Verify the exact contracting entity, licence number, regulator register entry, permitted products, client-money protections and complaint route.

## 2. Broker execution models

The labels below describe common industry structures. They are not quality ratings, and marketing labels such as “ECN” or “STP” do not independently prove how every order is handled.

| Model / label | Typical description | What to verify |
|---|---|---|
| Dealing desk / market maker | Broker may quote prices and act as principal to the client trade; it may manage or hedge its net exposure. | Execution policy, conflict disclosures, price formation, requotes, slippage policy and entity regulation. |
| STP (straight-through processing) | Orders are described as routed to one or more external counterparties or liquidity providers. | Actual routing, aggregation, last-look/rejection policy, markups and execution report. |
| ECN-style access | Describes electronic matching or access to a network of participants; retail “ECN” accounts may still be broker-specific arrangements. | Whether orders interact with a genuine venue/network, commission schedule, depth availability and counterparty structure. |
| DMA (direct market access) | Client orders are routed to a market/venue under defined access arrangements. | Venue, order handling, market access eligibility, exchange/venue fees and whether the product is actually exchange-traded. |
| Hybrid | Broker may use different handling routes depending on instrument, account, size, risk or other factors. | Written execution policy and how the user's specific account/instrument is handled. |

**Key principle:** A model label does not prove fairness, low cost or fast execution. Compare observable execution quality and legal protections, not just account marketing.

## 3. Broker due diligence and safety checks

Before funding an account, independently verify:

1. Exact legal entity named in the client agreement and account-opening documents.
2. Licence number and status directly on the regulator's official register.
3. Whether the register's website, phone, address and domain match the broker's contact details (clone-firm risk).
4. Whether the entity is authorised to provide the specific service and product in the user's country.
5. Client-money segregation, compensation-scheme eligibility and negative-balance policy; these protections vary and may not apply to every client or product.
6. Dispute resolution, withdrawal procedures, dormant-account fees and complaint escalation.
7. Execution policy, order rejection, slippage, stop execution, market gaps and trading-hours rules.
8. Instrument contract specifications, minimum/maximum volume, volume step, tick size/value, margin rate and stop-out level.
9. Full costs: spread, commission, swap/financing, currency conversion, data/platform fees and any other charges.
10. Deposit/withdrawal rails, account-name matching, payment fees and withdrawal conditions.

A regulator's name or logo on a website is not proof. Search the regulator's own register and confirm the precise legal entity. Regulation in one jurisdiction does not automatically protect clients contracting with a different offshore affiliate.

## 4. Bid, ask, spread, points, pips and ticks

- **Bid:** price at which the trader can generally sell.
- **Ask:** price at which the trader can generally buy.
- **Spread:** Ask − Bid. A market buy typically opens at Ask and a market sell at Bid; closing occurs on the opposite side, so spread is an immediate trading cost.
- **Point:** platform/broker display increment. Its meaning depends on symbol digits and platform conventions.
- **Tick size:** minimum permitted price increment for the instrument.
- **Tick value:** monetary value of one tick for a specified trade volume.
- **Pip:** conventional FX price unit. For many non-JPY FX pairs, 1 pip = 0.0001; for many JPY pairs, 1 pip = 0.01. A broker may display fractional pips (pipettes).
- **Gold/XAUUSD:** there is no universal retail-CFD pip convention. Some brokers call 0.01 a pip or point; others use different digits, contract sizes or tick values. Always use the symbol specification, not an assumed gold pip size.

### Spread conversion

Let:
- (A) = ask price;
- (B) = bid price;
- (s_p) = spread in price units;
- (u) = the explicitly chosen pip size.

$$
s_p=A-B
$$

$$
	ext{spread in pips}=rac{A-B}{u}
$$

**Example only:** If XAUUSD bid is 2030.10 and ask is 2030.25, the spread is 0.15 in price units. If (and only if) the broker's documented convention defines one pip as 0.01, that equals 15 such pips/points. The same quote could be described differently under another broker's convention.

### Spread cost

For a contract with (Q) base units/ounces per lot and (L) lots, where the quote currency is also the account currency:

$$
	ext{spread cost}=(A-B)	imes Q	imes L
$$

This simplified formula excludes currency conversion and assumes a linear contract. Use the broker's tick-value/contract specification for the actual instrument. For a standard XAUUSD CFD contract of 100 troy ounces per lot (only if the broker specifies 100), a 0.15 price spread at 1.00 lot corresponds to (0.15	imes100=$15) before commission and slippage.

## 5. Commission, swap, slippage and total trading cost

- **Commission:** explicit fee charged per trade volume, often per side (open and close) or round turn. “$X per lot” must be checked to see whether it is per side or round trip.
- **Swap / financing:** overnight financing or rollover adjustment. It can be positive or negative, depends on instrument and direction, and may be multiplied on specified rollover days.
- **Slippage:** difference between requested/observed reference price and actual fill price. It can be positive or negative.
- **Spread markup:** broker-added difference in quoted prices.
- **Conversion cost:** cost when profit, loss or fees are converted into the account's deposit currency.

A useful all-in estimate is:

$$
C_{total}=C_{spread}+C_{commission}+C_{slippage}+C_{swap}+C_{conversion}+C_{other}
$$

Do not double-count spread: if a backtest enters at Ask and exits at Bid (or vice versa) using historical bid/ask quotes, spread is already reflected in those fills. Add only costs not already embedded.

### Commission example

If commission is $3 per lot per side, a 0.50-lot trade opened and later closed costs:

$$
3	imes0.50	imes2=$3.00
$$

This assumes the fee is exactly $3 per lot per side and excludes other charges.

## 6. Position sizing and risk formulas

Risk must be calculated from the stop distance and instrument value, not selected by emotion or by a fixed lot size.

### Risk budget

$$
R_{\$}=E	imesrac{r}{100}
$$

Where (E) is account equity and (r) is the chosen risk percentage.

Example: $2,500 equity and 0.5% planned risk gives (R_{\$}=$12.50). This is a mathematical example, not a recommendation that 0.5% is safe or suitable.

### General contract-based position size

For a linear instrument whose quote currency equals the account currency:

$$
L=rac{R_{\$}-C_{fixed}}{D	imes Q+C_{variable}}
$$

A clearer practical form is to use the broker's loss-per-lot calculation:

$$
L=rac{	ext{risk budget}}{	ext{estimated stop loss per 1.00 lot, including costs}}
$$

Where:
- (L) = lot size;
- (D=|P_{entry}-P_{SL}|) = stop distance in price units;
- (Q) = contract units per lot;
- costs include estimated round-turn commission, adverse slippage and any applicable fees.

For FX pairs where the quote currency differs from the account currency, convert the pip value into the account currency using the relevant conversion rate. The safest method is to use the platform's order calculator or broker-provided tick value and independently verify it.

### Pip-value method

$$
	ext{pip value}=	ext{pip size}	imes	ext{units per lot}	imes L
$$

Then:

$$
L=rac{R_{\$}}{	ext{stop pips}	imes	ext{pip value per pip per lot}+	ext{cost per lot}}
$$

The definition of “pip” and units per lot must match the symbol specification.

### Stop-loss distance and monetary risk

For a linear contract:

$$
	ext{gross loss}=|P_{entry}-P_{SL}|	imes Q	imes L
$$

Actual loss may be larger due to gaps, slippage, spread changes, commission and financing. A stop order is not a guaranteed execution price during fast or discontinuous markets unless the product explicitly provides guaranteed-stop terms.

### Risk/reward ratio

$$
RR=rac{|P_{TP}-P_{entry}|}{|P_{entry}-P_{SL}|}
$$

This is a price-distance ratio. It is not a win-probability estimate and does not include asymmetric costs unless monetary net outcomes are used.

### Expectancy

$$
\mathbb{E}[R]=p_w\overline{W}-(1-p_w)\overline{L}
$$

Where (p_w) is win probability, (overline W) average win and (overline L) average loss, all measured in the same unit (for example, R-multiples) and after costs for net expectancy. A positive historical estimate can be noisy and may not persist.

### Break-even win rate

If average net win is $W$ and average net loss magnitude is $L$, both measured after costs:

$$
p_{BE}=\frac{L}{W+L}
$$

If reward/risk is $R=W/L$, the simplified no-cost form is:

$$
p_{BE}=\frac{1}{1+R}
$$

This is a mathematical break-even point, not a target win rate. Realized results must include commission, spread, slippage, swap and any other applicable charges.

### Drawdown

$$
DD_t=rac{PeakEquity_t-Equity_t}{PeakEquity_t}	imes100%
$$

Maximum drawdown is the maximum observed (DD_t) over the selected period. State whether drawdown is based on balance or equity; floating P/L makes these differ.

### Leverage and margin

Leverage is exposure relative to required margin; it does not reduce the economic loss from a given price movement.

A simplified margin estimate:

$$
\text{margin}\approx\frac{\text{notional exposure}}{\text{leverage}}
$$

Actual CFD margin can use instrument-specific rates, tiers, hedged-margin rules, currency conversion and dynamic risk settings. Margin is not the same as maximum loss.

## 7. Risk-management controls

A written plan should define these before a trading session:

- Maximum planned risk per trade and maximum aggregate open risk.
- Maximum daily and weekly loss, including floating equity loss.
- Maximum number of consecutive losses and a mandatory stop condition.
- Whether correlated positions count toward the same risk budget.
- No widening a stop-loss to avoid accepting the originally defined loss. If the setup is invalidated, exit according to the plan.
- No adding to a losing position unless a separately tested, pre-authorised strategy explicitly defines it.
- No revenge trading or increasing size to recover losses.
- Daily shutdown after reaching the loss limit; do not reset the limit by changing balance/equity references.
- Record intended risk, actual risk, fill, spread, commission, slippage and reason for any deviation.

A risk limit is a circuit breaker, not a target to use fully. Evaluation-account rules may define daily loss, maximum loss, equity/balance basis, reset time, consistency and minimum trading days differently. Read the exact current agreement for the specific firm and account.

## 8. Choosing a broker for scalping, intraday and swing trading

There is no universally “best broker.” Suitability depends on instrument, account entity, jurisdiction, strategy frequency, average holding time, size and execution data. Compare brokers on the same symbol and session using a demo or small controlled test.

| Trading style | Most important checks | Common failure modes |
|---|---|---|
| Scalping | Stable low all-in cost; tight spread during the actual session; low and consistent latency; fill quality; execution/rejection policy; minimum stop distance; no restrictive order rules. | Spread widening, commission overlooked, slippage, requotes/rejections, latency, execution restrictions, stop-level constraints. |
| Intraday | Consistent spreads and execution through active sessions/news; transparent commission; reliable platform/data; margin and exposure rules. | News volatility, spread expansion, partial fills, rollover costs if positions remain open, server interruptions. |
| Swing | Overnight swap/financing, weekend gaps, corporate/contract adjustments where relevant, margin buffers, stop execution, instrument trading hours and long-term entity stability. | Financing drag, weekend gaps, sudden margin changes, stop slippage, forced liquidation. |

### Broker comparison worksheet

Collect these values for the exact account and symbol:

| Item | Record |
|---|---|
| Contracting legal entity and regulator | Exact registered entity, licence and register link |
| Instrument | Exact symbol (e.g., XAUUSD or XAUUSDm) |
| Account type | Standard, raw/commission, etc. |
| Contract size and tick specification | Units/ounces per lot, tick size and tick value |
| Spread | Median, 90th/95th percentile and maximum during the strategy's trading hours |
| Commission | Per side or round turn, per lot and account currency |
| Slippage | Distribution of positive and negative slippage on comparable orders |
| Execution | Rejection rate, fill latency, partial fills, stop behavior |
| Financing | Long/short swap, calculation basis and rollover schedule |
| Margin | Initial/maintenance margin, leverage tiers and stop-out |
| Trading restrictions | News, scalping, EA, minimum holding time, stop distance, order limits |
| Withdrawal and support | Test process, fees, timing and complaint route |

Averages alone can hide dangerous tails. For scalping, record spread and slippage distributions during the exact trading window, not only the broker's advertised minimum spread.

## 9. Broker-aware backtesting and execution research

A credible simulation should model:
1. Bid/ask quotes rather than assuming every fill occurs at mid-price.
2. Spread changes by time of day and market conditions.
3. Commission using the correct per-side/round-turn convention.
4. Slippage, including adverse-tail scenarios.
5. Swap/financing for positions crossing rollover.
6. Tick size, contract size, volume step, minimum/maximum lot and margin rules.
7. Market closures, gaps, rejected orders and unavailable quotes where data supports them.
8. Exact broker entity, account type, symbol mapping, data source and time zone.

Keep broker-specific cost evidence versioned and fingerprinted. Do not mix costs from one broker, entity, account type or symbol with another and call the result portable.

**Stress testing:** report baseline costs plus adverse spread/slippage scenarios. A strategy that survives only the advertised minimum spread is not robust.

## 10. What this means for PulseViper

The repository has more than educational material: it contains a legacy calculation-only RiskEngine and a separate broker-bound execution-cost research pipeline. They are distinct components and must not be conflated.

### 10.1 Legacy RiskEngine

Source: `02_AI/Core/risk_engine.py`; test: `04_Testing/ai/core/test_risk_engine.py`.

The engine calculates risk amount, validates stop-loss/take-profit direction, computes reward/risk, applies a configurable spread-points ceiling and derives position size from:

$$
PositionSize=\frac{RiskAmount}{|Entry-SL|\times ValuePerPriceUnit}
$$

Its defaults include 1% requested risk, 0.1%–2% clamp, fixed $1 risk for $3–$100 balances, $3 minimum balance, 0.01 volume step/minimum, 100 maximum lot size, 1.5 minimum reward/risk and 300 spread points. Confidence multipliers are 0 below 50, 0.50 from 50 to under 65, 0.75 from 65 to under 80 and 1.00 at 80 or above.

**Critical limitations:** This module does not query broker specifications, determine the actual contract tick value, perform account-currency conversion, include commission/slippage/swap in its position-size formula, or connect to MT5/place orders. Its `value_per_price_unit` defaults to 1.0 and must not be assumed correct for XAUUSD. Its spread validation accepts `None`, so quote freshness/availability must be enforced by the caller. The small-account fixed-$1 policy is legacy code behavior, not a risk recommendation.

### 10.2 Broker metadata and execution-cost research

Sources:
- `02_AI/MarketIntelligence/broker_metadata_adapter.py`
- `02_AI/MarketIntelligence/adaptive_execution_cost.py`
- `02_AI/MarketIntelligence/empirical_cost_intelligence.py`

The broker metadata adapter is read-only: it consumes an already initialized MT5-compatible API and a resolved symbol. It does not initialize MT5, select symbols, submit orders or modify positions. The cost calculator requires an explicit broker/server/symbol/account/specification profile, validates contract size and volume min/max/step, and supports only specified linear calculation modes. Unsupported calculation modes fail closed.

The adaptive cost calculator evaluates counterfactual BUY and SELL outcomes using executable bid/ask quotes, round-trip commission, entry/exit slippage, signed swap and FX conversion when needed. It does not connect to a broker or execute orders. Unknown required cost inputs raise errors rather than becoming zero.

The empirical cost estimator is bound to broker/server/symbol/account/specification identity. It calculates descriptive distributions for spread and observed fill costs, checks timestamps/freshness and minimum sample policies, and supports baseline/conservative/stress percentiles. Its defaults (including 100 spread samples and 30 fills per leg/side group) are engineering evidence gates, not universal statistical sufficiency guarantees.

**Critical distinction:** These research modules do not mean the legacy RiskEngine is broker-aware, nor do they authorize live execution. The broker-specific cost outputs are research estimates, not automatically connected to runtime order routing.

### 10.3 Evidence and tests

Relevant tests include:
- `04_Testing/ai/core/test_risk_engine.py`
- `04_Testing/ai/shadow/test_broker_metadata_adapter.py`
- `04_Testing/ai/shadow/test_adaptive_execution_cost.py`
- `04_Testing/ai/shadow/test_empirical_cost_intelligence.py`
- `04_Testing/ai/shadow/test_information_coefficient.py`
- `04_Testing/ai/shadow/test_sharpe_research_statistics.py`
- `04_Testing/ai/shadow/test_overfitting_research.py`

These paths establish that test files exist. This documentation audit inspected source and test definitions; it does not claim those tests were executed during this update.

For the complete indicator and statistical-method source traceability catalogue, see [Theory and Research Reference](Theory_and_Research_Reference.md).

## 11. Glossary

- **Equity:** account balance plus floating profit/loss, subject to platform conventions.
- **Balance:** closed-trade account value before floating P/L.
- **Notional:** market exposure represented by the position.
- **Margin:** collateral required to maintain a position.
- **Stop-out:** broker/platform threshold at which positions may be forcibly closed.
- **R-multiple:** net or gross trade result divided by the trade's initial planned risk; state which convention is used.
- **Liquidity:** ability to transact without excessive price impact; displayed volume/depth is not necessarily the full market.
- **Volatility:** variability of price/returns; high volatility can increase both opportunity and execution risk.
- **Market gap:** discontinuity between available prices; a stop may fill beyond its trigger.
- **Negative balance protection:** contractual/regulatory protection that may limit certain client losses; applicability varies by entity, jurisdiction and client classification.

## 12. Reference sources for further study

Use primary sources and current official documents when checking broker-specific or regulatory claims:

- Financial Conduct Authority (FCA), Financial Services Register and consumer warnings: https://www.fca.org.uk/
- Australian Securities and Investments Commission (ASIC), professional registers and investor information: https://asic.gov.au/
- Cyprus Securities and Exchange Commission (CySEC): https://www.cysec.gov.cy/
- Commodity Futures Trading Commission (CFTC): https://www.cftc.gov/
- National Futures Association (NFA), BASIC registration lookup: https://www.nfa.futures.org/basicnet/
- MetaTrader 5 symbol specifications and trading operations documentation: https://www.metatrader5.com/
- cTrader trading and symbol specification documentation: https://help.ctrader.com/

Always confirm current regulator records, legal terms and broker specifications directly. This reference list is not a ranking and does not imply that every authority supervises every broker or CFD product discussed here.
