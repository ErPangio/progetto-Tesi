from dataclasses import dataclass, field
from typing import List, Union, Optional

"""
RuleNode
 ├── condition: BinaryCondNode
 │               ├── left: IndicatorNode
 │               │          ├── name: "SMA"
 │               │          ├── source: IdentifierNode("close")  
 │               │          └── window: 20
 │               ├── op: ">"
 │               └── right: ConstantNode(50)
 └── action: ActionNode
                 ├── action_type: "LONG"
                 └── quantity: 100
"""

# --- Nodi Base ---
@dataclass(kw_only=True)
class ASTNode:
    """Classe base per tutti i nodi dell'AST.
    Serve a dire che ogni elemento della nostra strategia è un 'nodo'."""
    line: int | None = None  # Numero di riga nel file sorgente (opzionale)
    pass

# --- Espressioni e Valori ---
@dataclass
class ConstantNode(ASTNode):
    """Rappresenta un valore fisso, come il numero '50' o una stringa."""
    value: Union[float, int, str]

@dataclass
class IdentifierNode(ASTNode):
    """Rappresenta il nome di una variabile (es. 'fast_period') o un prezzo (es. 'close')."""
    name: str

@dataclass
class IndicatorNode(ASTNode):
    """Indicatore calcolato su una feature: price.ma(10), price.zscore(20)."""
    name: str                 # "ma" oppure "zscore"
    source: IdentifierNode    # la feature su cui si calcola (es. price)
    window: int               # ampiezza della finestra, in barre

@dataclass
class AbsNode(ASTNode):
    """Valore assoluto di un'espressione: abs(price.zscore(20))."""
    operand: ASTNode

# --- Condizioni e Operatori ---
@dataclass
class BinaryCondNode(ASTNode):
    """Rappresenta un confronto matematico: es. sinistra > destra."""
    left: ASTNode
    op: str
    right: ASTNode

@dataclass #estesione non usata
class LogicalCondNode(ASTNode):
    """Rappresenta operazioni logiche tra più condizioni (AND / OR)."""
    left: ASTNode
    op: str  # 'AND' oppure 'OR'
    right: ASTNode

# --- Azioni e Regole ---

@dataclass
class SizingNode(ASTNode):
    """Rappresenta la dimensione della posizione: SIZE fixed(1) oppure SIZE percent(0.02)."""
    kind: str       # "fixed" oppure "percent"
    value: float

@dataclass
class ActionNode(ASTNode):
    """Rappresenta cosa fare quando una condizione si avvera (es. BUY 100)."""
    action_type: str  # 'SHORT' oppure 'LONG'

@dataclass
class ExitRuleNode(ASTNode):
    """Rappresenta una regola di uscita: EXIT WHEN condizione."""
    condition: ASTNode

@dataclass
class EntryRuleNode(ASTNode):
    """Rappresenta una regola completa: WHEN condizione THEN azione."""
    condition: ASTNode
    action: ActionNode

@dataclass #estesione non usata
class ParameterDeclNode(ASTNode):
    """Rappresenta la dichiarazione di un parametro iniziale (es. fast_period = 10)."""
    name: str
    value: Union[float, int, str]

# --- Nodo Radice ---
@dataclass
class StrategyNode(ASTNode):
    """Rappresenta l'intera strategia."""
    name: str
    entry_rules: List[EntryRuleNode] = field(default_factory=list)
    exit_rules: List[ExitRuleNode] = field(default_factory=list)
    sizing: Optional[SizingNode] = None