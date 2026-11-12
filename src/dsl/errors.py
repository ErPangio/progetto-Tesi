class DSLError(Exception):
    """Errore di una strategia, con la riga del file che l'ha causato."""

    def __init__(self, message: str, line: int | None = None):
        self.message = message
        self.line = line
        super().__init__(message)

    def __str__(self) -> str:
        if self.line is None:
            return self.message
        return f"riga {self.line}: {self.message}"