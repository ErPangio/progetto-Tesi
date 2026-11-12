## Descrizione

**L'inventore di strategie** è un piccolo linguaggio (DSL) per descrivere strategie di trading
in modo leggibile, per esempio:

    STRATEGY MovingAverageCross

    WHEN price.ma(10) > price.ma(30)
    THEN LONG

    SIZE percent(0.02)

Il programma viene letto da un parser (Python + Lark), trasformato in un albero (AST) e
controllato da un validatore che segnala gli errori con riga e descrizione.
Interprete e backtester su dati storici sono le prossime fasi del progetto.

Progetto di tesi triennale. Il backtest serve a confrontare strategie, non a prevedere
guadagni futuri.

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

## Uso da terminale

Per controllare una o più strategie (parser + validatore) c'è lo script `check_strategies.py`,
che legge tutti i file `.strategy` di una cartella:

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
python -c "from dsl.parser import parse_strategy; from dsl.validator import validate; print(validate(parse_strategy(open('stategy/examples/always_long.strategy').read())))"
```

`[]` significa nessun errore. Per ora non esistono interprete e backtester: nessuna
strategia produce ancora segnali o risultati.

## Stato e prossimi passi

Fatto: grammatica, parser, AST, transformer, validatore di base, test, strategie di esempio.

Da fare, in ordine:

1. Note sull'errore per ogni file in `examples/invalid`.
2. Controlli del validatore su finestre (`ma`, `zscore` > 0), `percent` e `fixed`.
3. Decidere CoinFlip: `random` nella grammatica oppure moneta in Python.
4. Supporto a `EXIT WHEN` (oggi il validatore lo rifiuta).
5. Baseline delle strategie in Python puro e caricamento di un dataset piccolo.
6. Interprete dell'AST, poi backtester con metriche.
7. Test di equivalenza tra le strategie in Python e quelle in DSL.

## Incongruenze note da sistemare

Grammatica e linguaggio:

- `random` non è tra le feature: `coin_flip.strategy` non parsa.
- `volatility` è accettata dal parser ma non è ancora definita come si calcola.
- Non esiste `WHEN true`: "sempre long" usa `WHEN price > 0` come condizione sempre vera.
- Non c'è sintassi per i commenti nei file `.strategy`.
- Il golden cross è scritto come confronto di stato (`ma(5) > ma(20)`), non come vero attraversamento.
- `EXIT WHEN` viene letto dal parser ma rifiutato dal validatore.

Validatore e semantica:

- `price.ma(-10)` e `SIZE percent(2.5)` passano senza errori: i due test `xfail` li segnalano.
- Da decidere: cosa succede se due regole d'entrata (LONG e SHORT) sono vere nella stessa barra.
- Da decidere: priorità tra regola d'uscita e regola d'entrata.
- Gli errori hanno due tipi diversi: quelli di sintassi (`UnexpectedInput` di Lark) e quelli semantici (`DSLError`).

Codice e struttura:

- `LogicalCondNode` e `ParameterDeclNode` non sono usati: la grammatica non ha operatori logici né parametri.
- Correggere errori dei test
