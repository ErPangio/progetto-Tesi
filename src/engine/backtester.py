from dataclasses import dataclass


@dataclass
class Trade:
    side: int                 # +1 LONG, -1 SHORT
    entry: int                # indice della barra di entrata
    quantity: float
    exit: int = -1            # indice della barra di chiusura
    gross: float = 0.0        # guadagno lordo accumulato
    cost: float = 0.0         # costo (entrata + uscita), messo alla chiusura
    closed_at_end: bool = False

    @property
    def net(self) -> float:
        return self.gross - self.cost

@dataclass
class BacktestResult:
    gains: list[float]
    costs: list[float]
    quantities: list[float]
    balance: list[float]
    equity: list[float]
    trades: list[Trade]
    initial_capital: float

    @property
    def total_return(self) -> float:
        return self.equity[-1] / self.initial_capital - 1


def _quantity(kind: str, value: float, balance: float,
              price: float, point_value: float) -> float:
    if kind == "fixed":
        return value
    if kind == "percent":
        return value / 100 * balance / (price * point_value)
    raise ValueError(f"size kind sconosciuto: {kind}")

def _close(trade: Trade, t: int, cost_points: float,
           point_value: float, at_end: bool = False) -> float:
    """Chiude l'operazione, scrive costo e uscita, restituisce il costo."""
    trade.exit = t
    trade.cost = 2 * cost_points * trade.quantity * point_value
    trade.closed_at_end = at_end
    return trade.cost

def run_backtest(prices, positions, size_kind, size_value,
                 initial_capital=100_000.0, cost_points=0.0,   #qui puoi cambiare il capitale iniziale e il costo in punti per operazione
                 point_value=1.0) -> BacktestResult:
    n = len(prices)
    balance = equity = initial_capital
    prev = 0
    open_trade = None
    trades = []
    gains, costs, quantities, balances, equities = [], [], [], [], []

    for t in range(n):
        qty = open_trade.quantity if open_trade else 0.0
        gain = prev * (prices[t] - prices[t - 1]) * qty * point_value if t > 0 else 0.0
        equity += gain
        if open_trade:
            open_trade.gross += gain

        cost = 0.0
        pos = positions[t]
        if pos != prev:
            if open_trade:                                   # chiude la vecchia
                cost += _close(open_trade, t, cost_points, point_value)
                balance += open_trade.net
                trades.append(open_trade)
                open_trade = None
            if pos != 0:                                     # apre la nuova
                q = _quantity(size_kind, size_value, balance, prices[t], point_value)
                open_trade = Trade(side=pos, entry=t, quantity=q)

        if t == n - 1 and open_trade:                        # chiusura virtuale
            cost += _close(open_trade, t, cost_points, point_value, at_end=True)
            balance += open_trade.net
            trades.append(open_trade)
            quantity_now = open_trade.quantity
            open_trade = None
        else:
            quantity_now = open_trade.quantity if open_trade else 0.0

        equity -= cost
        prev = pos
        gains.append(gain)
        costs.append(cost)
        quantities.append(quantity_now)
        balances.append(balance)
        equities.append(equity)

    return BacktestResult(gains, costs, quantities, balances, equities, trades, initial_capital)