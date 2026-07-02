"""Three tool-calling strategies, one fixed workflow, full token ledgers.

The workflow: "read the latest sales-call transcript from the drive, find the
matching CRM account, and attach a short call summary as a note."

Strategy A -- upfront tool loading: every tool schema enters context at
session start, and every intermediate payload (the full transcript, the full
record list) round-trips through the model.

Strategy B -- shell only: no schemas, but also no typed contracts. The agent
spends discovery turns (--help output, a failed call, an error message,
a retry) and the payloads still flow through the model.

Strategy C -- code mode: the agent searches the catalog, imports only the
two tools it needs (their compact typed signatures are all that enters
context), and writes one script. The transcript and record list are
processed inside the runtime; the model only ever sees a short summary
and a confirmation.
"""

from catalog import (CRM_RECORDS, CRM_RECORDS_JSON, TRANSCRIPT,
                     all_schemas_text, find_tools, signature_text)
from tokens import Ledger

TASK_PROMPT = ("Read the latest sales-call transcript from the drive, find the "
               "matching CRM account, and attach a short call summary as a note.")

SUMMARY_NOTE = ("Call summary: pipeline pain at month-end close; ~30 seats plus "
                "two contractor pods; security questionnaire owner confirmed; "
                "EMEA rollout targeted for Q2; success metric is 60% dashboard "
                "adoption by Q3. Next step: circulate summary, confirm owners "
                "by Friday.")


def run_upfront_mcp() -> Ledger:
    led = Ledger()
    led.add("task", "user prompt", TASK_PROMPT)
    # Every schema for every connected server, loaded at session start.
    led.add("tool schemas", "all 18 tool definitions", all_schemas_text())
    # Turn 1: search for the file; the result list passes through the model.
    led.add("data through model", "drive.search_files result",
            '{"files": [{"file_id": "f_301", "name": "Acme call 2026-05-06"}]}')
    # Turn 2: fetch transcript; the WHOLE transcript passes through the model.
    led.add("data through model", "full transcript", TRANSCRIPT)
    # Turn 3: search CRM; the full record list passes through the model.
    led.add("data through model", "crm.list_records result", CRM_RECORDS_JSON)
    # Turn 4: write the note; the summary is model-authored output.
    led.add("model output", "summary note + tool call", SUMMARY_NOTE)
    led.add("data through model", "crm.create_note confirmation",
            '{"status": "ok", "note_id": "note_9917"}')
    return led


def run_cli_only() -> Ledger:
    led = Ledger()
    led.add("task", "user prompt", TASK_PROMPT)
    # No schemas -- but no contracts either, so the agent discovers by trial.
    led.add("discovery", "drive --help output",
            "usage: drive search [--query Q] [--type T] [--max N]\n"
            "       drive fetch FILE_ID [--format text|pdf]\n"
            "       drive recent [--days D]\n"
            "Search and download files. Output is plain text unless --json "
            "is passed. Exit codes: 0 ok, 1 usage error, 2 auth error, "
            "3 not found. See 'drive help <command>' for details on flags, "
            "quoting rules, and examples of combining filters.")
    led.add("discovery", "failed crm call + error",
            "$ crm records --account 'Acme Analytics'\n"
            "error: unknown flag --account (did you mean --account-id?). "
            "Run 'crm records --help' for usage.")
    led.add("discovery", "crm records --help output",
            "usage: crm records --account-id ID [--type contact|deal|task]\n"
            "       crm note --parent-id ID --body TEXT\n"
            "Records are printed one JSON object per line.")
    # Payloads still pass through the model to be reasoned about.
    led.add("data through model", "full transcript", TRANSCRIPT)
    led.add("data through model", "crm records (JSONL)", CRM_RECORDS_JSON)
    led.add("model output", "summary note + final command", SUMMARY_NOTE)
    led.add("data through model", "note confirmation", '{"status": "ok"}')
    return led


def run_code_mode() -> Ledger:
    led = Ledger()
    led.add("task", "user prompt", TASK_PROMPT)

    # Step 1: search the catalog instead of loading it.
    hits = find_tools(["transcript", "file", "note", "account"])
    needed = [t for t in hits if t["name"] in
              ("drive.search_files", "drive.fetch_file",
               "crm.search_accounts", "crm.create_note")]
    led.add("tool schemas", "imported signatures only",
            "\n".join(signature_text(t) for t in needed))

    # Step 2: the model writes ONE script (model output, enters context once).
    script = (
        "files = drive_search_files(query='sales call', file_type='document', max_results=1)\n"
        "text = drive_fetch_file(file_id=files[0]['file_id'])['content']\n"
        "account = crm_search_accounts(query='Acme Analytics', status='')[0]\n"
        "summary = summarize_locally(text)  # runs in the runtime, not the model\n"
        "crm_create_note(parent_id=account['account_id'], body=summary)\n"
        "print('note attached:', len(summary), 'chars')\n"
    )
    led.add("model output", "agent-authored script", script)

    # Step 3: the runtime executes the script. The transcript (~8k chars) and
    # the record list are consumed INSIDE the runtime. Simulate that work to
    # keep the accounting honest -- none of it enters the ledger.
    _ = len(TRANSCRIPT.splitlines())          # transcript parsed in-runtime
    _ = [r for r in CRM_RECORDS               # records filtered in-runtime
         if r["account"] == "Acme Analytics"]

    # Step 4: only the script's stdout returns to the model.
    led.add("data through model", "runtime stdout",
            "note attached: 312 chars")
    return led


STRATEGIES = [
    ("A. upfront tool loading", run_upfront_mcp),
    ("B. shell only", run_cli_only),
    ("C. code mode", run_code_mode),
]
