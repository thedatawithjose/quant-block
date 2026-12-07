# quant-block

**Guardrails for AI coding agents that build trading strategies.**

An AI agent can write a backtest in minutes. It can also hand you a strategy that looks great and is fake: it peeks at future data, retries the out-of-sample test until it wins, or claims "all tests pass" without running them. This repository holds two small, dependency-free tools that catch those failures with code instead of trusting the agent's word.

| Folder | What it does |
|---|---|
| [`quant-harness/`](quant-harness/) | A research harness for strategy development: causality (look-ahead) checks, walk-forward selection, cost stress tests, a final holdout that can be opened **once**, and a tamper-evident audit log. |
| [`vibe-guard/`](vibe-guard/) | A fail-closed gate: it runs the checks a project declares and blocks the change if a critical one fails. Agent claims never count as evidence. |

Both use only the Python standard library.

## Example: catching look-ahead bias

Here is the same moving-average rule written twice. The only difference is one line: the leaky version includes the current bar's close in its average, a price that does not exist yet when the trade opens at that bar's open.

The prices are a random walk with no drift, so no real edge exists.

```
$ cd quant-harness && python examples/lookahead_demo.py
Zero-drift random walk, 1000 bars, seed 7, MA lookback 20

strategy   return %  win rate %  trades  harness check
leaky        1723.2        62.8     980  FAIL (current bar affected decisions through 20)
clean         -17.3        49.7     980  PASS
```

The leaky strategy "returns" +1,723%. The real result of the same idea is noise. Across seeds 1 to 10 the leaky version always shows between +1,500% and +2,350%, while the clean one moves between -50% and +41%.

The harness check does not look at returns at all. It changes the current bar's prices, then the future bars' prices, and verifies that past decisions stay identical. If they change, the strategy is reading data it could not have known, and the check fails. Code: [`causality_checks.py`](quant-harness/causality_checks.py), demo: [`examples/lookahead_demo.py`](quant-harness/examples/lookahead_demo.py).

## What else the harness enforces

- **One-shot holdout.** Research is frozen and recorded before the final out-of-sample run. A second attempt, or a crash and retry, is refused.
- **Budgets that persist.** Every backtest attempt counts, including failed ones, so an agent cannot quietly run hundreds of variants.
- **Realistic costs.** Fees and slippage are set by the operator. Stress tests rerun the engine at 2x and 3x costs instead of subtracting a guess.
- **Provenance.** Each run records the dataset hash, engine version, parameters, seed and costs.
- **Audit trail.** Events go to an append-only SQLite chain. Edits are detected.

Details and limits: [`quant-harness/README.md`](quant-harness/README.md).

## Run it

Python 3.11+ on Linux or macOS. No packages to install.

```bash
cd quant-harness
python examples/lookahead_demo.py              # the example above
python -m unittest discover -s tests -v        # 49 tests
python demo.py --state demo_state.sqlite       # full research workflow on synthetic data

cd ../vibe-guard
python3 test_gate.py                           # gate self-tests
```

## Limits

- All demos use synthetic data. Connecting a real backtester or broker means implementing the adapter described in `quant-harness/README.md`.
- The causality check covers decisions made at each bar's open from closed bars. It does not check fill timing, PnL accounting or multi-timeframe data.
- `vibe-guard` runs on the same machine as the agent, so it makes cheating detectable, not impossible. See [`vibe-guard/TRADE-OFFS.md`](vibe-guard/TRADE-OFFS.md).

## History

This repo started as a full research workspace (agent rule documents, experiment logs, certification runs). It was trimmed to the two working tools above. The original workspace is kept in the branch [`archive/workspace-snapshot-2026-11-25`](https://github.com/thedatawithjose/quant-block/tree/archive/workspace-snapshot-2026-11-25).
