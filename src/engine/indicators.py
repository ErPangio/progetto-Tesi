"""Indicatori e feature per l'interprete del DSL.

Ogni funzione prende una lista di valori (float o None) e restituisce una lista
della stessa lunghezza. None = valore non definito. Una finestra è definita solo
se contiene `window` valori tutti definiti. Indipendente da engine/baselines.py
(duplicazione voluta: serve al test di equivalenza 9.4).
"""
import math


def _rolling(values, window, fn):
    out = []
    for i in range(len(values)):
        w = values[i + 1 - window : i + 1] if i + 1 >= window else None
        out.append(None if w is None or any(v is None for v in w) else fn(w))
    return out


def _mean(w):
    return sum(w) / len(w)


def _stdev(w):
    m = _mean(w)
    return math.sqrt(sum((x - m) ** 2 for x in w) / (len(w) - 1))


def simple_return(prices):
    """price[t] / price[t-1] - 1; None alla prima barra (o se manca un prezzo)."""
    return [None] + [
        None if a is None or b is None else b / a - 1
        for a, b in zip(prices, prices[1:])
    ]


def ma(values, window):
    return _rolling(values, window, _mean)


def zscore(values, window):
    sd = _rolling(values, window, _stdev)
    mean = ma(values, window)
    return [
        None if s is None or s == 0 or v is None else (v - m) / s
        for v, m, s in zip(values, mean, sd)
    ]


def volatility(prices, window):
    """Dev. standard (N-1) degli ultimi `window` rendimenti semplici."""
    return _rolling(simple_return(prices), window, _stdev)