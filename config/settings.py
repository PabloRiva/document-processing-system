"""
Central configuration for the application.
"""

# ── Analysis ──────────────────────────────────────────────────────────────────

DEFAULT_TOP_N: int = 5

STOPWORDS: frozenset[str] = frozenset({
    # Articles & prepositions
    "el", "la", "los", "las", "de", "y", "en", "a", "un", "una", "del",
    "al", "lo", "por", "con", "sin", "sobre", "entre",
    # Pronouns
    "se", "su", "sus", "nos", "ese", "eso", "otra",
    # Verbs
    "es", "son", "fue", "ser", "ha", "han", "hay", "puede",
    # Conjunctions & connectors
    "que", "no", "ni", "si", "ya", "mas", "como", "porque",
    "cuando", "hasta", "desde", "también", "para", "todos", "contra",
})

SUPPORTED_EXTENSIONS: tuple[str, ...] = (".txt",)
FILE_ENCODING: str = "utf-8"