# L'inventore di strategie

Un piccolo linguaggio (DSL) per descrivere strategie di trading in modo leggibile, e il programma che le legge, le controlla, le esegue sui prezzi storici e ne calcola le metriche. Progetto di tesi triennale: il backtest serve a **confrontare** strategie, non a prevedere guadagni futuri.

```
STRATEGY MovingAverageCross

WHEN price.ma(10) > price.ma(30)
THEN LONG

WHEN price.ma(10) < price.ma(30)
THEN SHORT

SIZE percent(2)
```

La strada che fa un programma:

```
file .strategy → parser (Python + Lark) → AST → validatore → interprete → backtester → metriche
                                                 (errori con riga e motivo)  (LONG/SHORT/FLAT)
```

Accanto al linguaggio ci sono le **baseline**: le stesse strategie scritte direttamente in Python puro. Servono come riferimento indipendente: i test confrontano posizioni e P&L del DSL con quelli delle baseline.

## Installazione

Requisiti: Python 3.10 o superiore e Git.

```
git clone <URL-del-repository>
cd progettoDSL
python -m venv .venv
```

Attiva l'ambiente virtuale:

- Windows (PowerShell): `.venv\Scripts\Activate.ps1`
- macOS / Linux: `source .venv/bin/activate`

Installa il progetto con le dipendenze di sviluppo:

```
pip install -e ".[dev]"
```

## Comandi

Tutti i comandi si lanciano dalla **cartella principale** del progetto.

| Cosa vuoi fare | Comando |
|---|---|
| Lanciare tutti i test | `pytest -v` |
| Lanciare un solo file di test | `pytest tests/test_equivalence.py` |
| Controllare le strategie valide | `python check_strategies.py strategy/examples` |
| Controllare le strategie con errori | `python check_strategies.py strategy/examples/invalid` |
| Backtest di tutte le strategie di una cartella | `python -m scripts.save_backtest_table data/gold_daily.csv strategy/examples` |
| Stesso backtest sulle ultime 60 barre | `python -m scripts.save_backtest_table data/gold_daily.csv strategy/examples 60` |
| Baseline in Python puro (prove veloci) | `python scripts/run_baseline.py data/gold_daily.csv 42 60` |
| Salvare le tabelle delle baseline | `python scripts/save_baseline_table.py data/gold_daily.csv 42` |
| Convertire un CSV scaricato | `python scripts/convert_to_standard.py data/DateOpen.csv data/gold_daily.csv` |

### Controllare le strategie

`check_strategies.py` legge i file `.strategy` di una cartella (senza scendere nelle sottocartelle) e stampa per ognuno:

- `OK`: sintassi valida e nessun errore del validatore;
- `SINTASSI: riga N, colonna M`: il parser non riesce a leggere il programma;
- `ERRORI: [...]`: il programma è ben formato ma il validatore lo rifiuta, con riga e motivo.

`coin_flip.strategy` dà `SINTASSI` di proposito: la moneta esiste solo in Python.

### Backtest di tutte le strategie

Per ogni file `.strategy` della cartella: lettura, validazione, posizioni, backtest e metriche. I file che non parsano o non passano il validatore vengono saltati con un messaggio. Il risultato è stampato e salvato in `results/backtest_summary.csv` (la cartella `results/` non è nel repository), con le colonne:

`strategy, trades, final_equity, return_pct, max_drawdown, max_drawdown_pct, win_rate, win_rate_gross, avg_duration, sharpe`

I parametri sono in cima a `scripts/save_backtest_table.py`: capitale iniziale 100.000, costo 0, `point_value` 1, 252 periodi all'anno. Una strategia senza operazioni ha le metriche vuote (`None`).

### Eseguire una strategia dal codice

Posizioni a ogni barra (`1` LONG, `-1` SHORT, `0` FLAT) e barre in conflitto:

```
python -c "import pandas as pd; from src.dsl.parser import parse_strategy; from engine.interpreter import run; r = run(parse_strategy(open('strategy/examples/mean_reversion.strategy').read()), pd.read_csv('data/gold_daily.csv')); print(r.positions[:20], r.conflicts)"
```

Backtest e metriche di una sola strategia, con un costo di 0,5 punti per unità e per lato:

```python
import pandas as pd
from src.dsl.parser import parse_strategy
from engine.interpreter import run
from engine.backtester import run_backtest
from engine import metrics

df = pd.read_csv("data/gold_daily.csv")
s = parse_strategy(open("strategy/examples/moving_average_cross.strategy").read())
positions = run(s, df).positions
r = run_backtest(df["close"].tolist(), positions, s.sizing.kind, s.sizing.value,
                 initial_capital=100_000, cost_points=0.5)
print(r.equity[-1], r.total_return, metrics.n_trades(r.trades), metrics.sharpe(r.equity))
```

## Struttura del progetto

```
src/dsl/            grammatica (strategy.lark), parser, AST, transformer, validatore
src/engine/         loader dei dati, indicatori, interprete, backtester, metriche, baseline
strategy/           file .strategy (examples/ e examples/invalid/ per esempi e casi di prova)
scripts/            tabella del backtest, baseline, conversione dei dati
tests/              test automatici (pytest)
check_strategies.py controllo di parser e validatore su una cartella
data/               dati storici di sviluppo (gold_daily.csv)
results/            output generati (non è nel repository)
```

## Il linguaggio

Un programma ha un nome, una o più regole d'entrata e una dimensione della posizione:

```
STRATEGY MeanReversion

WHEN price.zscore(10) < -2
THEN LONG

WHEN price.zscore(10) > 2
THEN SHORT

EXIT WHEN abs(price.zscore(10)) < 0.5

SIZE percent(2)
```

- **Feature:** `price` (= `close`), `volume`, `return` (rendimento semplice, `price[t] / price[t-1] - 1`) e `hl`, la coppia `high`/`low` della barra: un confronto con `hl` è vero se lo soddisfa almeno uno dei due valori (`hl < x` equivale a `low < x`, `hl > x` a `high > x`); `==` non è ammesso.
- **Indicatori:** `feature.ma(n)`, `feature.zscore(n)` e `price.volatility(n)` (deviazione standard degli ultimi n rendimenti, con N−1, giornaliera e non annualizzata); funzione `abs(...)`.
- **Confronti:** `>`, `<`, `>=`, `<=`, `==`.
- **Uscita:** `EXIT WHEN` è una regola unica, valida sia per LONG sia per SHORT.
- **Dimensione:** `SIZE fixed(n)` (quantità: unità, contratti o lotti; intero positivo) oppure `SIZE percent(x)` (punti percentuali del capitale: `percent(2)` = 2%).

### Come viene eseguito un programma

- Entrata e uscita avvengono alla chiusura della barra in cui la condizione è vera.
- Una condizione con un valore non definito (per esempio una media mobile senza abbastanza barre) è falsa.
- Entrata e uscita vere insieme: vince l'entrata. Un'entrata opposta inverte la posizione direttamente (conta come due operazioni).
- Una regola LONG e una SHORT vere insieme: la posizione diventa FLAT e la barra è registrata come conflitto.
- C'è una sola posizione alla volta.

### Backtester e metriche

- Capitale iniziale e `point_value` espliciti; P&L in punti di prezzo.
- `percent(x)` si calcola sul capitale corrente (capitale composto), quantità frazionaria fissata all'entrata.
- Costo di transazione `cost_points`: per unità e per lato, addebitato alla chiusura; zero di default.
- Una posizione aperta a fine serie viene chiusa all'ultimo prezzo.
- Metriche: numero di operazioni, win rate netto e lordo, durata media (in barre), drawdown massimo (assoluto e in %, sull'equity di chiusura), Sharpe annualizzato (N−1), rendimento cumulato.
- Quando una metrica non si può calcolare (nessuna operazione, deviazione standard zero) vale `None`, non 0.

### Regole del validatore

Il validatore rifiuta un programma con riga e motivo quando:

1. non ha nessuna regola d'entrata;
2. manca `SIZE` (dichiarato due volte è un errore del transformer);
3. `ma` ha una finestra minore di 1;
4. `zscore` o `volatility` hanno una finestra minore di 2;
5. `volatility` ha una sorgente diversa da `price`;
6. `percent` non è compreso tra 0 (escluso) e 100, oppure ha più di 2 cifre decimali;
7. `fixed` non è un intero positivo;
8. `hl` è usata in un modo non ammesso: con `==`, su entrambi i lati, dentro `abs(...)` o come sorgente di un indicatore.

Il validatore guarda solo il programma e non i dati: se la strategia usa `volume` o `hl` e nel dataset mancano le colonne `volume`, `high` o `low`, l'errore viene dall'interprete quando parte.

## Formato dei dati

Il repository contiene solo `data/gold_daily.csv` (future sull'oro `GC=F`, giornaliero, 252 barre dal 13/11/2025 al 13/11/2026), già nel formato standard. Fonte e condizioni d'uso sono da verificare. Il formato è un CSV con:

- `timestamp` (obbligatoria), in ISO 8601: `2026-11-13` per dati giornalieri, `2026-11-13 14:30:00` per dati intraday, in UTC;
- `close` (obbligatoria);
- `open`, `high`, `low`, `volume` (facoltative);
- cella vuota per un dato mancante;
- una sola serie e una sola frequenza per file;
- righe in ordine crescente di tempo, senza timestamp duplicati;
- nessuna colonna extra: il loader si ferma con un errore chiaro.

Nel DSL `price` significa `close`. `scripts/convert_to_standard.py` converte un CSV scaricato con colonne `Date, Open, High, Low, Close, Adj Close, Volume`; va adattato se il formato è diverso.

## Test

I test coprono parser, AST, transformer, validatore, indicatori, interprete, backtester e metriche, con valori calcolati a mano. In più:

- **casi limite:** finestra più lunga della serie, serie costante, nessuna operazione, posizione aperta a fine serie;
- **riproducibilità:** due esecuzioni identiche danno risultati identici, e la moneta con lo stesso seed dà le stesse posizioni;
- **equivalenza:** su 6 strategie di esempio le posizioni e il P&L del DSL coincidono con quelli delle baseline in Python puro (a dimensione 1, senza costi).

I test che usano `data/gold_daily.csv` si lanciano dalla cartella principale.

## Limiti noti

- **Esecuzione alla chiusura:** ottimistica; uno stop toccato dentro la candela non si vede. Il drawdown guarda solo le chiusure.
- **Costi:** un solo parametro cumulativo. Non ci sono commissione percentuale, swap, slippage variabile, valuta, tasse.
- **Dati:** un solo strumento, 252 giorni, un solo periodo. `GC=F` è una serie continua di un future, di cui non è verificato il trattamento del rollover. Lo Sharpe su un anno è molto instabile.
- **Linguaggio:** niente `AND`/`OR`/`NOT`, valori passati, stop loss, take profit, più posizioni insieme, più asset. Non c'è sintassi per i commenti nei file `.strategy`.
- **Colonne:** il controllo che il dataset abbia `high`, `low` o `volume` è nell'interprete, non nel validatore.
- **Conflitti:** l'avviso è per ora la lista delle barre (`conflicts`).
- `coin_flip.strategy` non parsa: la moneta resta solo in Python.
- Lo z-score usa N−1: con finestra N il valore assoluto non supera (N−1)/√N, quindi la soglia ±2 non scatta mai con finestre sotto 6.
- `LogicalCondNode` e `ParameterDeclNode` non sono usati; restano riferimenti a `BUY` in `ast_nodes.py` e in un test.
- `src/dsl/` si importa come `from src.dsl...`, `src/engine/` come `engine`: funziona dalla cartella principale.