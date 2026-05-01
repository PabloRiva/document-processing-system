"""
TextAnalyzer

Uses aiofiles to read files without blocking the event loop.
"""

import re
import unicodedata
import aiofiles
from config.settings import FILE_ENCODING, STOPWORDS
from core.interfaces import TextAnalyzer
from core.models import FileAnalysis


class TextAnalyzer(TextAnalyzer):
    """
    Analyzes text files asynchronously.

    aiofiles.open() returns an async context manager — `async for line`
    yields each line without blocking the event loop while the OS
    fetches the next disk block.
    """

    async def analyze(self, file_path: str) -> FileAnalysis:
        line_count = 0
        total_words = 0
        filtered_word_count = 0
        word_frequencies: dict[str, int] = {}

        async with aiofiles.open(file_path, "r", encoding=FILE_ENCODING) as file:
            async for line in file:
                line_count += 1
                tokens = self._tokenize(line)
                total_words += len(tokens)

                meaningful_tokens = self._filter_stopwords(tokens)
                filtered_word_count += len(meaningful_tokens)

                for token in meaningful_tokens:
                    word_frequencies[token] = word_frequencies.get(token, 0) + 1

        return FileAnalysis(
            line_count=line_count,
            total_words=total_words,
            filtered_words=filtered_word_count,
            word_frequencies=word_frequencies,
        )

    # ── Private helpers ─────────────

    def _tokenize(self, text: str) -> list[str]:
        """Normalize and split text into word tokens."""
        return re.findall(r"\b\w+\b", self._normalize(text))

    def _normalize(self, text: str) -> str:
        """Lowercase and strip diacritical marks (accents)."""
        decomposed = unicodedata.normalize("NFD", text.lower())
        return "".join(char for char in decomposed if unicodedata.category(char) != "Mn")

    def _filter_stopwords(self, tokens: list[str]) -> list[str]:
        return [token for token in tokens if token not in STOPWORDS]