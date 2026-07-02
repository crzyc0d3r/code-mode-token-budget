"""Compare the token budget of three tool-calling strategies. Stdlib only.

Usage:
    python main.py
"""

from strategies import STRATEGIES

CATEGORIES = ["task", "tool schemas", "discovery", "data through model",
              "model output"]


def main() -> None:
    results = []
    for name, run in STRATEGIES:
        results.append((name, run()))

    header = f"{'category':<22}" + "".join(f"{name:>28}" for name, _ in results)
    print(header)
    print("-" * len(header))
    for cat in CATEGORIES:
        row = f"{cat:<22}"
        for _, ledger in results:
            row += f"{ledger.total(cat):>28,}"
        print(row)
    print("-" * len(header))
    row = f"{'TOTAL':<22}"
    totals = [ledger.total() for _, ledger in results]
    for t in totals:
        row += f"{t:>28,}"
    print(row)

    base = totals[0]
    print()
    for (name, _), t in zip(results, totals):
        saved = 100.0 * (base - t) / base
        print(f"{name:<28} {t:>7,} tokens   ({saved:5.1f}% less than upfront loading)")

    print()
    print("Per-strategy detail:")
    for name, ledger in results:
        print(f"\n{name}")
        for category, label, tokens in ledger.entries:
            print(f"  [{category:<18}] {label:<38} {tokens:>7,}")

    print()
    print("Reading the results:")
    print("- Upfront loading pays for all 18 schemas plus every intermediate")
    print("  payload flowing through the model.")
    print("- Shell-only drops the schemas but pays discovery turns (help text,")
    print("  a failed call, a retry) and still pipes the payloads through.")
    print("- Code mode imports two typed signatures, processes the transcript")
    print("  and records inside the runtime, and returns one line of stdout.")
    print("  Typed contracts AND lazy loading -- that is the whole trick.")


if __name__ == "__main__":
    main()
