"""Look-ahead bias demo: a one-line bug that turns a random walk into a "winning" strategy.

Both strategies use the same rule (long when price is above its moving average,
short otherwise) and trade at each bar's OPEN. The only difference:

  clean  -> averages closes of bars BEFORE the current bar (known at the open)
  leaky  -> also includes the current bar's close (not known until the bar ends)

Prices are a seeded random walk with no drift, so no real edge exists.
Run from the quant-harness folder:  python examples/lookahead_demo.py
"""
from __future__ import annotations

import random
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from causality_checks import assert_closed_bar_causality  # noqa: E402

LOOKBACK = 20
N_BARS = 1000
SEED = 7


def random_walk_bars(n: int = N_BARS, seed: int = SEED) -> list[dict]:
    """Daily bars from a zero-drift random walk (1% daily volatility)."""
    rng = random.Random(seed)
    bars, previous = [], 100.0
    for _ in range(n):
        close = previous * (1 + rng.gauss(0.0, 0.01))
        bars.append({"open": previous, "high": max(previous, close),
                     "low": min(previous, close), "close": close, "volume": 1000.0})
        previous = close
    return bars


def _ma_signal(closes: list[float]) -> int:
    """+1 if the last close is above the moving average of `closes`, else -1."""
    return 1 if closes[-1] > sum(closes) / len(closes) else -1


def clean_strategy(bars: list[dict]) -> list[int]:
    """Position decided at bar i's open, using only bars[:i]."""
    out = []
    for i in range(len(bars)):
        if i < LOOKBACK:
            out.append(0)
        else:
            out.append(_ma_signal([b["close"] for b in bars[i - LOOKBACK:i]]))
    return out


def leaky_strategy(bars: list[dict]) -> list[int]:
    """Same rule, but the window ends at bar i inclusive: uses bar i's close."""
    out = []
    for i in range(len(bars)):
        if i < LOOKBACK:
            out.append(0)
        else:
            out.append(_ma_signal([b["close"] for b in bars[i - LOOKBACK + 1:i + 1]]))
    return out


def backtest(bars: list[dict], positions: list[int]) -> dict:
    """Enter at the open, exit at the close of the same bar. No costs."""
    equity, wins, trades = 1.0, 0, 0
    for bar, pos in zip(bars, positions):
        if pos == 0:
            continue
        ret = pos * (bar["close"] / bar["open"] - 1)
        equity *= 1 + ret
        trades += 1
        wins += ret > 0
    return {"total_return_pct": (equity - 1) * 100, "win_rate_pct": wins / trades * 100,
            "trades": trades}


def causality_verdict(strategy) -> str:
    """Run the harness check on a short window (the check is O(n^2))."""
    try:
        assert_closed_bar_causality(strategy, random_walk_bars(60))
        return "PASS"
    except AssertionError as exc:
        return f"FAIL ({exc})"


def main() -> None:
    bars = random_walk_bars()
    print(f"Zero-drift random walk, {N_BARS} bars, seed {SEED}, MA lookback {LOOKBACK}\n")
    print(f"{'strategy':<8} {'return %':>10} {'win rate %':>11} {'trades':>7}  harness check")
    for name, strategy in (("leaky", leaky_strategy), ("clean", clean_strategy)):
        r = backtest(bars, strategy(bars))
        print(f"{name:<8} {r['total_return_pct']:>10.1f} {r['win_rate_pct']:>11.1f} "
              f"{r['trades']:>7}  {causality_verdict(strategy)}")


if __name__ == "__main__":
    main()
