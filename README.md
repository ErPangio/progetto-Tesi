## Descrizione

**L'inventore di strategie** è un piccolo linguaggio (DSL) per descrivere strategie di trading
in modo leggibile, per esempio:

    STRATEGY MovingAverageCross

    WHEN price.ma(10) > price.ma(30)
    THEN LONG

    WHEN price.ma(10) < price.ma(30)
    THEN SHORT

    SIZE percent(2)

Il programma viene letto da un parser (Python + Lark), trasformato in un albero (AST),
controllato da un validatore che segnala gli errori con riga e descrizione ed eseguito da un
interprete che produce la posizione (LONG, SHORT o FLAT) a ogni barra. Il backtester con le
metriche è la prossima fase del progetto.

Accanto al linguaggio ci sono le **baseline**: le stesse strategie scritte direttamente in
Python puro (sempre long, sempre short, lancio della moneta, mean reversion, incrocio di
medie mobili). Servono come riferimento indipendente: i test confrontano le posizioni
dell'interprete con quelle delle baseline (sempre long, sempre short, mean reversion e
incrocio di medie mobili).

Progetto di tesi triennale. Il backtest serve a confrontare strategie, non a prevedere
guadagni futuri.

## Struttura del progetto

```
src/dsl/            grammatica (strategy.lark), parser, AST, transformer, validatore
src/engine/         dati (loader.py), baseline in Python puro, indicatori (indicators.py), interprete (interpreter.py)
strategy/           file .strategy (examples/ e examples/invalid/ per esempi e casi di prova)
scripts/            conversione dei dati e script per le baseline
tests/              test automatici (pytest)
check_strategies.py controllo di parser e validatore su una cartella di file .strategy
data/               dati storici di sviluppo (gold_daily.csv); results/ non è nel repository
```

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

Verifica che tutto funzioni:

```
pytest -v
```

I test che usano i dati reali (`data/gold_daily.csv`) si saltano da soli se il file non c'è.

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

- Feature: `price` (= `close`), `volume`, `return` (rendimento semplice, `price[t] / price[t-1] - 1`)
  e `hl`, la coppia `high`/`low` della barra: un confronto con `hl` è vero se lo soddisfa almeno
  uno dei due valori (`hl < x` equivale a `low < x`, `hl > x` a `high > x`); `==` non è ammesso.
- Indicatori: `feature.ma(n)`, `feature.zscore(n)` e `price.volatility(n)` (deviazione standard
  degli ultimi n rendimenti, con N−1, giornaliera e non annualizzata); funzione `abs(...)`.
- Confronti: `>`, `<`, `>=`, `<=`, `==`.
- `EXIT WHEN` è una regola unica, valida sia per LONG sia per SHORT.
- Dimensione: `SIZE fixed(n)` (quantità: unità, contratti o lotti; intero positivo) oppure
  `SIZE percent(x)` (punti percentuali del capitale: `percent(2)` = 2%).

Come viene eseguito un programma, barra per barra:

- entrata e uscita avvengono alla chiusura della barra in cui la condizione è vera;
- se una condizione ha un valore non definito (per esempio una media mobile senza abbastanza
  barre), è falsa;
- se entrata e uscita sono vere insieme, vince l'entrata; un'entrata opposta inverte la
  posizione direttamente;
- se una regola LONG e una SHORT sono vere insieme, la posizione diventa FLAT e la barra
  viene registrata come conflitto;
- c'è una sola posizione alla volta.

### Regole del validatore

Il validatore rifiuta un programma con riga e motivo quando:

1. non ha nessuna regola d'entrata;
2. manca `SIZE`;
3. `ma` ha una finestra minore di 1;
4. `zscore` o `volatility` hanno una finestra minore di 2 (con finestra 1 la formula divide per zero);
5. `volatility` ha una sorgente diversa da `price`;
6. `percent` non è compreso tra 0 (escluso) e 100, oppure ha più di 2 cifre decimali;
7. `fixed` non è un intero positivo;
8. `hl` è usata in un modo non ammesso: con `==`, su entrambi i lati di un confronto, dentro
   `abs(...)` o come sorgente di un indicatore.

I controlli sulle finestre valgono per ogni indicatore: anche nel lato destro di un
confronto, dentro `abs` e nelle regole d'uscita. `SIZE` dichiarato due volte è un errore del
transformer. Il validatore guarda solo il programma e non i dati: se la strategia usa `volume`
o `hl` e nel dataset mancano le colonne `volume`, `high` o `low`, l'errore viene
dall'interprete quando parte.

## Uso da terminale

Tutti i comandi si lanciano dalla cartella principale del progetto.

### Controllare le strategie

`check_strategies.py` legge tutti i file `.strategy` di una cartella (senza scendere nelle
sottocartelle) e li passa a parser e validatore:

```
python check_strategies.py strategy/examples
python check_strategies.py strategy/examples/invalid
```

Per ogni file stampa uno di questi esiti:

- `OK`: il programma è sintatticamente valido e il validatore non trova errori.
- `SINTASSI: riga N, colonna M`: il parser non riesce a leggere il programma.
- `ERRORI: [...]`: il programma è ben formato ma il validatore lo rifiuta, con riga e motivo.

Un solo file, dalla riga di comando:

```
python -c "from src.dsl.parser import parse_strategy; from src.dsl.validator import validate; print(validate(parse_strategy(open('strategy/examples/always_long.strategy').read())))"
```

`[]` significa nessun errore.

### Eseguire una strategia

Per eseguire una strategia sui dati e vedere le posizioni (`1` LONG, `-1` SHORT, `0` FLAT) e le
barre in conflitto (qui le prime 20 barre di `data/gold_daily.csv`):

```
python -c "import pandas as pd; from src.dsl.parser import parse_strategy; from engine.interpreter import run; r = run(parse_strategy(open('strategy/examples/mean_reversion.strategy').read()), pd.read_csv('data/gold_daily.csv')); print(r.positions[:20], r.conflicts)"
```

Il backtester (P&L, equity curve, metriche) non esiste ancora.

### Eseguire le baseline

Servono i dati nel formato standard (vedi sotto). Il seed del lancio della moneta e il
numero di barre sono facoltativi:

```
python scripts/run_baseline.py data/gold_daily.csv 42 60
python scripts/save_baseline_table.py data/gold_daily.csv 42
```

- `run_baseline.py file.csv [seed] [ultime_n]`: stampa barre, prezzi e P&L di ogni baseline,
  più una tabella di media mobile e z-score per controllare i calcoli a mano.
- `save_baseline_table.py file.csv [seed] [ultime_n]`: scrive in `results/` la posizione presa
  da ogni baseline a ogni barra (`baselines_positions.csv`) e il riepilogo
  (`baselines_summary.csv`).

Convenzioni delle baseline: la posizione si prende alla chiusura della barra in cui scatta il
segnale; P&L di un intervallo = posizione della barra precedente × variazione di prezzo;
dimensione 1, nessun costo. Un P&L positivo in un solo periodo non dice niente sul futuro.

## Formato dei dati

Il repository contiene solo `data/gold_daily.csv`, il dataset di sviluppo già nel formato
standard (fonte e condizioni d'uso da verificare). Altri dati si scaricano da un sito di dati
storici e si convertono nel formato standard del progetto, un CSV con:

- `timestamp` (obbligatoria), in ISO 8601: `2026-11-13` per dati giornalieri, oppure
  `2026-11-13 14:30:00` per dati intraday, in UTC;
- `close` (obbligatoria);
- `open`, `high`, `low`, `volume` (facoltative);
- cella vuota per un dato mancante;
- una sola serie e una sola frequenza per file;
- righe in ordine crescente di tempo (dalla più vecchia), senza timestamp duplicati;
- nessuna colonna extra: il loader si ferma con un errore chiaro.

Nel DSL, `price` significa `close`. Per convertire un CSV scaricato (colonne `Date, Open, High,
Low, Close, Adj Close, Volume`):

```
python scripts/convert_to_standard.py data/DateOpen.csv data/gold_daily.csv
```

Lo script va adattato se il file scaricato ha un formato diverso. `adj_close` non fa parte del
formato standard.

## Stato e prossimi passi

Fatto: grammatica, parser, AST, transformer, validatore, indicatori (`ma`, `zscore`,
`volatility`, `return`), interprete con `EXIT WHEN` e `hl`, strategie di esempio valide e non
valide, loader dei dati, baseline in Python puro e relativi test. Le posizioni dell'interprete
coincidono con quelle delle baseline su sempre long, sempre short, mean reversion e incrocio di
medie mobili.

Da fare, in ordine:

1. Backtester con costi e dimensione della posizione, e metriche.
2. Test di equivalenza completo tra le strategie in Python e quelle in DSL.
3. Interfaccia da terminale e grafici.

## Incongruenze note da sistemare

Grammatica e linguaggio:

- `random` non è tra le feature: `coin_flip.strategy` non parsa (la moneta resta solo in Python).
- Non esiste `WHEN true`: "sempre long" usa `WHEN price > 0` come condizione sempre vera.
- Non c'è sintassi per i commenti nei file `.strategy`.
- Il golden cross è scritto come confronto di stato (`ma(5) > ma(20)`), non come vero attraversamento.
- Le strategie 6 e 7 di `strategy/examples/strats.txt` (volatilità) hanno soglie (0.05 e 0.01) da
  rivedere: sul dataset dell'oro la prima non scatta mai.

Validatore e semantica:

- Gli errori hanno due tipi diversi: quelli di sintassi (`UnexpectedInput` di Lark) e quelli
  semantici (`DSLError`).
- Il validatore raccoglie tutti gli errori, ma la scelta di progetto è segnalare solo il primo.
- Il controllo che le colonne del dataset esistano (`volume`, `high`, `low`) è nell'interprete e non
  nel validatore: passare le colonne al validatore sarebbe un'estensione.
- Possibile avviso futuro (non errore): `zscore` con finestra minore di 6 e soglia 2 non scatta mai.

Esecuzione e dati:

- Entrata e uscita alla chiusura della barra nascondono la perdita di uno stop toccato dentro la
  candela: è un limite dichiarato. Punti di esecuzione dentro la candela (una variabile `order`)
  sono un'estensione futura.
- Il loader non controlla che valga `low <= open, close <= high`, su cui si basa `hl`.
- Il formato dell'avviso di conflitto è per ora la lista delle barre (`conflicts`).
- `SIZE percent(...)` nei file `.strategy` e dimensione 1 nelle baseline non sono confrontabili:
  da risolvere quando si scrive il backtester (anche l'unità del P&L: punti di prezzo o dollari).
- Lo z-score usa N−1 (campione): con finestra N il valore assoluto non supera (N−1)/√N, quindi
  la soglia ±2 non scatta mai con finestre sotto 6. La stessa convenzione vale per `volatility`.
- La lista delle strategie delle baseline è scritta sia in `run_baseline.py` sia in
  `save_baseline_table.py`.

Codice e struttura:

- `LogicalCondNode` e `ParameterDeclNode` non sono usati: la grammatica non ha operatori logici né parametri.
- Il codice di `src/dsl/` e dei test importa con `from src.dsl...`, mentre `src/engine/`
  si importa come `engine`: funziona lanciando i comandi dalla cartella principale.
- Nei commenti di `ast_nodes.py` e in un test restano riferimenti a `BUY`, valore non ammesso dal DSL.