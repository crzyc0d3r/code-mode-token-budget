"""Deterministic token accounting (no model calls, no network).

We approximate tokens as len(text) // 4, the usual rule of thumb for English
text and JSON. The absolute numbers are approximate; the RATIOS between
strategies are the point of the demo.
"""


def count_tokens(text: str) -> int:
    """Approximate the token count of a string."""
    return max(1, len(text) // 4)


class Ledger:
    """Track everything that enters the model's context, by category."""

    def __init__(self) -> None:
        self.entries: list[tuple[str, str, int]] = []  # (category, label, tokens)

    def add(self, category: str, label: str, text: str) -> None:
        self.entries.append((category, label, count_tokens(text)))

    def total(self, category: str | None = None) -> int:
        return sum(t for c, _, t in self.entries
                   if category is None or c == category)

    def breakdown(self) -> dict[str, int]:
        out: dict[str, int] = {}
        for category, _, tokens in self.entries:
            out[category] = out.get(category, 0) + tokens
        return out
