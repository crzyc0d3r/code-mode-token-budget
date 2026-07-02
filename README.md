# code-mode-token-budget

An offline, fully deterministic demo of why "MCP vs CLI" was the wrong
question for agent tooling — and what "code mode" actually buys. It runs one
fixed workflow ("read a sales-call transcript, find the matching CRM account,
attach a summary note") under three tool-calling strategies and prints an
itemized token ledger for each.

No API keys, no network, no model calls: a `len(text) // 4` token
approximation over realistic mock schemas and payloads. Absolute numbers are
approximate; the *ratios* between strategies are the point.

## The three strategies

| Strategy | Typed contracts? | Lazy loading? | Where the data flows |
| --- | --- | --- | --- |
| A. Upfront tool loading | yes | no — all 18 schemas at session start | every payload round-trips through the model |
| B. Shell only | no | yes | discovery turns (`--help`, failed call, retry) + payloads still through the model |
| C. Code mode | yes | yes — import only what you use | payloads processed inside the runtime; model sees one line of stdout |

Strategy C reproduces the pattern behind Anthropic's "code execution with
MCP" and Cloudflare's Code Mode: the model writes a short script; the tool
definitions enter context only as compact typed signatures on the import
lines; loops, filtering, and summarization happen in the runtime instead of
round-tripping through the model. Neither MCP nor the CLI "wins" — they stop
being the runtime and become the primitives the runtime composes.

## CODE MAP

| File | Responsibility |
| --- | --- |
| `tokens.py` | `count_tokens` approximation and the `Ledger` that itemizes everything entering model context by category |
| `catalog.py` | Mock world: 18 verbose MCP-style tool schemas across 5 servers, catalog search, compact typed signatures, fake payloads (8k-char transcript, 40 CRM records) |
| `strategies.py` | The three strategy simulations, each returning a filled `Ledger` for the same workflow |
| `main.py` | Runs all three, prints the category table, per-item detail, and percent savings vs upfront loading |

## Architecture

```mermaid
flowchart LR
    C[catalog.py<br/>18 schemas + fake payloads] --> A[Strategy A<br/>upfront loading]
    C --> B[Strategy B<br/>shell only]
    C --> M[Strategy C<br/>code mode]
    A --> L1[Ledger]
    B --> L2[Ledger]
    M --> L3[Ledger]
    L1 --> R[main.py<br/>comparison table + savings]
    L2 --> R
    L3 --> R
```

## Run it

```bash
python main.py    # stdlib only, Python 3.10+
```

Typical output: strategy A pays thousands of tokens in schemas and payload
round-trips; strategy C lands more than an order of magnitude lower because
only two typed signatures, one short script, and one line of stdout ever
enter the model's context.

## References

- Anthropic, "Code execution with MCP": https://www.anthropic.com/engineering/code-execution-with-mcp
- Cloudflare, "Code Mode": https://blog.cloudflare.com/code-mode/
- Model Context Protocol: https://github.com/modelcontextprotocol
