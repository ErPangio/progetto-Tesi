## Descrizione

**L'inventore di strategie** è un piccolo linguaggio (DSL) per descrivere strategie di trading
in modo leggibile, per esempio:

    STRATEGY MovingAverageCross

    WHEN price.ma(10) > price.ma(30)
    THEN LONG

    WHEN price.ma(10) < price.ma(30)
    THEN SHORT

    SIZE percent(0.02)

Il programma viene letto da un parser (Python + Lark), trasformato in un albero (AST) e
controllato da un validatore che segnala gli errori con riga e descrizione.
Interprete e backtester su dati storici sono le prossime fasi del progetto.

Accanto al linguaggio ci sono le **baseline**: le stesse strategie scritte direttamente in
Python puro (sempre long, sempre short, lancio della moneta, mean reversion, incrocio di
medie mobili). Servono come riferimento indipendente: più avanti i risultati dell'interprete
andranno confrontati con quelli delle baseline.

Progetto di tesi triennale. Il backtest serve a confrontare strategie, non a prevedere
guadagni futuri.

## Struttura del progetto

```
src/dsl/            grammatica (strategy.lark), parser, AST, transformer, validatore
src/engine/         caricamento dei dati (loader.py) e baseline in Python puro
strategy/           file .strategy (examples/ e examples/invalid/ per esempi e casi di prova)
scripts/            conversione dei dati e script per le baseline
tests/              test automatici (pytest)
check_strategies.py controllo di parser e validatore su una cartella di file .strategy
data/, results/     dati e risultati: non sono nel repository (vedi sotto)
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

`[]` significa nessun errore. Per ora non esistono interprete e backtester: le strategie
`.strategy` non producono ancora segnali o risultati.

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

I dati non sono nel repository: si scaricano da un sito di dati storici (fonte e condizioni
d'uso da verificare) e si convertono nel formato standard del progetto, un CSV con:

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

Fatto: grammatica (con `EXIT WHEN` a livello di sintassi), parser, AST, transformer,
validatore di base, strategie di esempio, loader dei dati, baseline in Python puro e relativi
test.

Da fare, in ordine:

1. Controlli del validatore su finestre (`ma`, `zscore` > 0), `percent` e `fixed`.
2. Decidere CoinFlip: `random` nella grammatica oppure moneta in Python.
3. Interprete dell'AST (con `EXIT WHEN`, oggi rifiutato dal validatore).
4. Backtester con metriche.
5. Test di equivalenza tra le strategie in Python e quelle in DSL.

## Incongruenze note da sistemare

Grammatica e linguaggio:

- `random` non è tra le feature: `coin_flip.strategy` non parsa.
- `volatility` è accettata dal parser ma non è ancora definita come si calcola.
- Non esiste `WHEN true`: "sempre long" usa `WHEN price > 0` come condizione sempre vera.
- Non c'è sintassi per i commenti nei file `.strategy`.
- Il golden cross è scritto come confronto di stato (`ma(5) > ma(20)`), non come vero attraversamento.
- `EXIT WHEN` viene letto dal parser ma rifiutato dal validatore.

Validatore e semantica:

- `price.ma(-10)` e `SIZE percent(2.5)` passano senza errori: i due test `xfail` li segnalano
  (e `negative_window_w`, `percent_out_of_range_w` in `strategy/examples/invalid/` danno `OK`).
- Da decidere: cosa succede se due regole d'entrata (LONG e SHORT) sono vere nella stessa barra.
- Da decidere: priorità tra regola d'uscita e regola d'entrata.
- Gli errori hanno due tipi diversi: quelli di sintassi (`UnexpectedInput` di Lark) e quelli
  semantici (`DSLError`).
- Il validatore raccoglie tutti gli errori, ma la scelta di progetto è segnalare solo il primo.

Dati e baseline:

- `SIZE percent(0.02)` nei file `.strategy` e dimensione 1 nelle baseline non sono confrontabili:
  da risolvere quando si scrive il backtester.
- Le baseline prendono la posizione alla chiusura della barra del segnale, senza slittamento
  alla barra successiva: da riesaminare quando si decide la temporizzazione.
- Lo z-score usa N−1 (campione): con finestra N il valore assoluto non supera (N−1)/√N, quindi
  la soglia ±2 non scatta mai con finestre sotto 6.
- La lista delle strategie delle baseline è scritta sia in `run_baseline.py` sia in
  `save_baseline_table.py`.

Codice e struttura:

- `LogicalCondNode` e `ParameterDeclNode` non sono usati: la grammatica non ha operatori logici né parametri.
- Il codice di `src/dsl/` e dei test importa con `from src.dsl...`, mentre `src/engine/`
  si importa come `engine`: funziona lanciando i comandi dalla cartella principale.