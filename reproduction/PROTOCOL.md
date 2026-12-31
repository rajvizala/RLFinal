# Offline experiment protocol

Use weekday sessions on a synthetic calendar with no holiday exclusions. All session dates are UTC calendar dates. The upper bound of each split is exclusive.

| Split | First date | Exclusive end | Use |
| --- | --- | --- | --- |
| Train | 2020-01-01 | 2020-07-01 | Fit policies and preprocessing statistics |
| Validation | 2020-07-01 | 2020-10-01 | Compare seeds and select configuration |
| Holdout | 2020-10-01 | 2021-01-01 | Evaluate the frozen configuration |

Reset portfolio state at each split. Use observations and rewards from the same split for its transitions. Build each decision from information available strictly before the execution close, and mark post-trade equity at that close. Keep rewards and future observations out of the decision input. Apply training-derived preprocessing unchanged to validation and holdout. Record seeds and freeze the configuration before calculating holdout metrics.

## Baselines and costs

Start each run with one unit of cash and no positions. Use the same dates and initial capital for every strategy and baseline. Buy-and-hold buys the synthetic study asset at the first close and holds through the final mark. The synthetic index baseline buys and holds a separately generated synthetic index series on the same dates. Fractional units are allowed. Require exact date alignment and positive finite prices, and fail on missing or duplicate sessions.

Charge 10 basis points per side of traded notional in the primary scenario. Evaluate 0, 10 and 25 basis points per side for cost sensitivity. For a fill, fee equals absolute quantity times execution price times basis points divided by 10,000. Charge fees on initial purchases and later rebalances, including both baseline entries. Normalize buy quantities to available cash after fees. Mark remaining positions at the final close without forced liquidation. Model no slippage, interest, taxes, leverage, or dividends.

## Simulator actions

Pass ordered session dates and closes for one split to `reproduction.simulator.Simulator`. Choose each action before calling `step`. A number from zero to one targets that fraction of post-fee equity in the asset. Use `None` to keep the existing share count. The simulator exposes the last completed mark for decisions and returns cash, units, signed traded notional, fees, equity and turnover after each step. Use a fresh instance for each split and fee scenario.

## Metrics

Let initial equity be one unit immediately before the first trade. Record post-fee marked equity once per session. Include the initial value in the running peak and as the denominator for the first session return.

| Metric | Convention |
| --- | --- |
| Session return | Current equity divided by previous equity, minus one |
| Cumulative return | Final equity divided by initial equity, minus one |
| Maximum drawdown | Largest loss from a running equity peak, reported as a nonnegative fraction |
| Gross turnover | Sum across sessions of absolute executed notional divided by that session's pre-trade marked equity, including entry |
| Annualized Sharpe ratio | Square root of 252 times mean session return divided by sample standard deviation, using a zero risk-free rate |

Report Sharpe as unavailable for fewer than two returns or zero return variance. Require positive finite equity for ratio calculations. Report the observed session count alongside metrics and compute comparisons only on equal dates. Annualization is a weekday-calendar convention for the simulation.
