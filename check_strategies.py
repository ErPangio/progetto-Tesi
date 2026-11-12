import sys
from pathlib import Path

from lark import UnexpectedInput

from src.dsl.errors import DSLError
from src.dsl.parser import parse_strategy
from src.dsl.validator import validate

folder = Path(sys.argv[1])
for path in sorted(folder.glob("*.strategy")):
    try:
        errors = validate(parse_strategy(path.read_text(encoding="utf-8")))
        print(f"{path.name:35} OK" if not errors else f"{path.name:35} ERRORI: {[str(e) for e in errors]}")
    except UnexpectedInput as e:
        print(f"{path.name:35} SINTASSI: riga {e.line}, colonna {e.column}")
    except DSLError as e:
        print(f"{path.name:35} ERRORE: {e}")