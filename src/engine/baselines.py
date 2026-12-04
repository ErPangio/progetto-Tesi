import random
import math

LONG = 1
SHORT = -1
FLAT = 0


def always_long(prices: list[float]) -> list[int]:
    """Posizione a ogni barra: sempre LONG."""
    return [LONG] * len(prices)


def always_short(prices: list[float]) -> list[int]:
    """Posizione a ogni barra: sempre SHORT."""
    return [SHORT] * len(prices)

def random_series(n: int, seed: int) -> list[float]:
    """n numeri casuali in [0, 1), riproducibili: lo stesso seed dà gli stessi numeri."""
    rng = random.Random(seed)
    return [rng.random() for _ in range(n)]


def coin_flip(prices: list[float], seed: int = 42) -> list[int]:
    """A ogni barra: LONG se il numero casuale è > 0.5, altrimenti SHORT."""
    return [LONG if u > 0.5 else SHORT for u in random_series(len(prices), seed)]


def moving_average(values: list[float], window: int) -> list[float | None]:
    """Media degli ultimi `window` valori. None finché non ce ne sono abbastanza."""
    return [
        None if i + 1 < window else sum(values[i + 1 - window : i + 1]) / window
        for i in range(len(values))
    ]


def zscore(values: list[float], window: int) -> list[float | None]:
    """(valore - media) / dev. standard (N-1) sugli ultimi `window` valori.
    None se mancano dati o se la dev. standard è 0."""
    out = []
    for i in range(len(values)):
        if i + 1 < window:
            out.append(None)
            continue
        w = values[i + 1 - window : i + 1]
        m = sum(w) / window
        sd = math.sqrt(sum((x - m) ** 2 for x in w) / (window - 1))
        out.append(None if sd == 0 else (values[i] - m) / sd)
    return out


def mean_reversion(prices: list[float], window: int, threshold: float, exit_threshold: float) -> list[int]:
    """z < -threshold -> LONG, z > +threshold -> SHORT.
    Se in posizione e |z| < exit_threshold -> FLAT (lo z-score è tornato vicino alla media).
    Altrimenti tiene la posizione. Se ingresso e uscita sono veri insieme, vince l'ingresso.
    Parte FLAT e resta FLAT finché lo z-score non è calcolabile."""
    positions = []
    current = FLAT
    for z in zscore(prices, window):
        if z is not None:
            if z < -threshold:
                current = LONG
            elif z > threshold:
                current = SHORT
            elif current != FLAT and abs(z) < exit_threshold:
                current = FLAT
        positions.append(current)
    return positions

def ma_cross(prices: list[float], fast: int = 10, slow: int = 30) -> list[int]:
    """media veloce > lenta -> LONG, veloce < lenta -> SHORT, uguali -> tiene la posizione.
    Parte FLAT e resta FLAT finché entrambe le medie non sono calcolabili."""
    positions = []
    current = FLAT
    for f, s in zip(moving_average(prices, fast), moving_average(prices, slow)):
        if f is not None and s is not None:
            if f > s:
                current = LONG
            elif f < s:
                current = SHORT
        positions.append(current)
    return positions


def pnl_per_interval(prices: list[float], positions: list[int], size: float = 1) -> list[float]:
    """P&L di ogni intervallo: la posizione presa alla barra t-1 guadagna la variazione fino a t."""
    if len(prices) != len(positions):
        raise ValueError("prezzi e posizioni devono avere la stessa lunghezza")
    return [
        positions[t - 1] * (prices[t] - prices[t - 1]) * size
        for t in range(1, len(prices))
    ]


def total_pnl(prices: list[float], positions: list[int], size: float = 1) -> float:
    return sum(pnl_per_interval(prices, positions, size))


def volatility(prices: list[float], window: int) -> list[float | None]:
    """Dev. standard (N-1) degli ultimi `window` rendimenti semplici. None finché non ci sono."""
    returns = [None] + [b / a - 1 for a, b in zip(prices, prices[1:])]
    out = []
    for i in range(len(returns)):
        w = returns[i + 1 - window : i + 1] if i + 1 >= window else None
        if w is None or None in w:
            out.append(None)
        else:
            mean = sum(w) / window
            out.append(math.sqrt(sum((x - mean) ** 2 for x in w) / (window - 1)))
    return out


def volatility_spike(prices: list[float], window: int = 20, threshold: float = 0.025) -> list[int]:
    """SHORT dalla prima barra con volatilità > soglia, poi resta SHORT (nessuna uscita)."""
    position, out = FLAT, []
    for v in volatility(prices, window):
        if v is not None and v > threshold:
            position = SHORT
        out.append(position)
    return out