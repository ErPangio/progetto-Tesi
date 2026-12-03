import math

EPS = 1e-9


def _share_positive(values):
    if not values:
        return None
    return sum(1 for v in values if v > EPS) / len(values)


def win_rate(trades):
    return _share_positive([t.net for t in trades])


def win_rate_gross(trades):
    return _share_positive([t.gross for t in trades])


def n_trades(trades):
    return len(trades)


def avg_duration(trades):
    if not trades:
        return None
    return sum(t.exit - t.entry for t in trades) / len(trades)



def _drawdowns(equity):
    peak = equity[0]
    out = []
    for e in equity:
        peak = max(peak, e)
        out.append((peak - e, peak))
    return out


def max_drawdown(equity):
    if not equity:
        return None
    return max(d for d, _ in _drawdowns(equity))


def max_drawdown_pct(equity):
    if not equity:
        return None
    return max(100 * d / p for d, p in _drawdowns(equity))


def sharpe(equity, periods_per_year=252, risk_free_rate=0.0):
    returns = [equity[i] / equity[i - 1] - 1 for i in range(1, len(equity))]
    if len(returns) < 2:
        return None
    mean = sum(returns) / len(returns)
    var = sum((r - mean) ** 2 for r in returns) / (len(returns) - 1)
    std = math.sqrt(var)
    if std < 1e-12:
        return None
    return (mean - risk_free_rate / periods_per_year) / std * math.sqrt(periods_per_year)