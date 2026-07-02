"""A mock multi-server tool catalog plus the fake data the tools return.

Five "servers" x several tools each, with realistically verbose JSON schemas
(descriptions, parameter docs, examples). This is the stuff that, in the
classic setup, gets loaded into the model's context the moment a session
starts -- whether or not the task needs it.
"""

import json

# ---------------------------------------------------------------------------
# Tool schemas
# ---------------------------------------------------------------------------

def _schema(server: str, name: str, summary: str, params: dict) -> dict:
    """Build a verbose, MCP-style tool definition."""
    return {
        "name": f"{server}.{name}",
        "description": (
            f"{summary} This tool is provided by the {server} server. "
            f"All requests are authenticated with the session credentials of "
            f"the connected {server} workspace. Results are returned as JSON. "
            f"Rate limits apply; on HTTP 429 back off exponentially and retry "
            f"at most three times. Timestamps are ISO-8601 in UTC. Pagination "
            f"uses an opaque cursor field; pass it back unchanged to fetch "
            f"the next page of results."
        ),
        "inputSchema": {
            "type": "object",
            "properties": {
                p: {"type": t, "description": d} for p, (t, d) in params.items()
            },
            "required": [p for p in params],
        },
    }


TOOLS: list[dict] = [
    # drive server
    _schema("drive", "search_files", "Search files by name, type, or owner.",
            {"query": ("string", "Full-text query matched against file names and content."),
             "file_type": ("string", "Optional MIME type filter, e.g. document, spreadsheet."),
             "max_results": ("integer", "Maximum number of files to return, 1-100.")}),
    _schema("drive", "fetch_file", "Download the full text content of a file.",
            {"file_id": ("string", "Opaque identifier returned by drive.search_files.")}),
    _schema("drive", "list_recent", "List recently modified files.",
            {"days": ("integer", "Look-back window in days, 1-90.")}),
    _schema("drive", "export_pdf", "Export a document as PDF and return a link.",
            {"file_id": ("string", "Identifier of the document to export.")}),
    # crm server
    _schema("crm", "search_accounts", "Find CRM accounts by name or domain.",
            {"query": ("string", "Account name, domain, or owner email."),
             "status": ("string", "Optional pipeline stage filter.")}),
    _schema("crm", "list_records", "List records (contacts, deals) for an account.",
            {"account_id": ("string", "Account identifier."),
             "record_type": ("string", "One of: contact, deal, task, note.")}),
    _schema("crm", "update_record", "Update fields on a CRM record.",
            {"record_id": ("string", "Record identifier."),
             "fields_json": ("string", "JSON object of field names to new values.")}),
    _schema("crm", "create_note", "Attach a note to an account or record.",
            {"parent_id": ("string", "Account or record the note belongs to."),
             "body": ("string", "Markdown body of the note, up to 10k chars.")}),
    # chat server
    _schema("chat", "list_channels", "List channels visible to the bot.",
            {"archived": ("boolean", "Whether to include archived channels.")}),
    _schema("chat", "post_message", "Post a message to a channel.",
            {"channel": ("string", "Channel name or id."),
             "text": ("string", "Message text; supports basic markdown.")}),
    _schema("chat", "fetch_thread", "Fetch all replies in a thread.",
            {"thread_id": ("string", "Root message identifier.")}),
    # repo server
    _schema("repo", "search_code", "Search source code across repositories.",
            {"query": ("string", "Code search query with optional path: filters."),
             "repo": ("string", "Optional repository filter, owner/name.")}),
    _schema("repo", "open_issue", "Open a new issue.",
            {"repo": ("string", "Repository, owner/name."),
             "title": ("string", "Issue title."),
             "body": ("string", "Issue body in markdown.")}),
    _schema("repo", "list_pull_requests", "List open pull requests.",
            {"repo": ("string", "Repository, owner/name."),
             "state": ("string", "open, closed, or all.")}),
    # tickets server
    _schema("tickets", "search", "Search support tickets.",
            {"query": ("string", "Full-text query."),
             "status": ("string", "Optional status filter.")}),
    _schema("tickets", "update_status", "Change the status of a ticket.",
            {"ticket_id": ("string", "Ticket identifier."),
             "status": ("string", "New status value.")}),
    _schema("tickets", "assign", "Assign a ticket to an agent.",
            {"ticket_id": ("string", "Ticket identifier."),
             "assignee": ("string", "Agent email address.")}),
    _schema("tickets", "add_comment", "Add an internal comment to a ticket.",
            {"ticket_id": ("string", "Ticket identifier."),
             "body": ("string", "Comment text.")}),
]


def schema_text(tool: dict) -> str:
    return json.dumps(tool, indent=2)


def all_schemas_text() -> str:
    return "\n".join(schema_text(t) for t in TOOLS)


def find_tools(keywords: list[str]) -> list[dict]:
    """Lightweight catalog search: the code-mode 'search' primitive."""
    hits = []
    for tool in TOOLS:
        blob = (tool["name"] + " " + tool["description"]).lower()
        if any(k.lower() in blob for k in keywords):
            hits.append(tool)
    return hits


def signature_text(tool: dict) -> str:
    """Compact typed signature: what a code-mode import actually costs."""
    props = tool["inputSchema"]["properties"]
    args = ", ".join(f"{p}: {v['type']}" for p, v in props.items())
    summary = tool["description"].split(" This tool")[0]
    return f"def {tool['name'].replace('.', '_')}({args}) -> dict  # {summary}"


# ---------------------------------------------------------------------------
# Fake payloads the tools return (deterministic, sized like real data)
# ---------------------------------------------------------------------------

def make_transcript() -> str:
    """Return an ~8k-char sales-call transcript."""
    lines = []
    speakers = ["AE (Dana)", "Customer (Lee)"]
    topics = [
        "current data pipeline and where it breaks during month-end close",
        "seat count for the analytics team and the two contractor pods",
        "security review timeline and the questionnaire owner",
        "pricing tier comparison against the incumbent vendor",
        "rollout plan for the EMEA subsidiaries in the second quarter",
        "integration with the existing warehouse and the reverse-ETL jobs",
        "renewal date of the incumbent contract and the notice period",
        "success criteria: dashboard adoption above sixty percent by Q3",
    ]
    for i in range(48):
        topic = topics[i % len(topics)]
        lines.append(f"[{i:02d}:{(i * 7) % 60:02d}] {speakers[i % 2]}: "
                     f"Following up on the {topic}; we agreed to circulate the "
                     f"summary and confirm owners before Friday.")
    return "\n".join(lines)


def make_crm_records() -> list[dict]:
    """Return 40 CRM records, ~6k chars as JSON."""
    return [
        {
            "record_id": f"rec_{i:04d}",
            "type": "deal" if i % 4 == 0 else "contact",
            "account": "Acme Analytics" if i % 3 == 0 else f"Account {i % 7}",
            "owner": f"owner{i % 5}@example.com",
            "stage": ["prospect", "evaluation", "negotiation", "closed"][i % 4],
            "last_touch": f"2026-04-{(i % 28) + 1:02d}",
        }
        for i in range(40)
    ]


TRANSCRIPT = make_transcript()
CRM_RECORDS = make_crm_records()
CRM_RECORDS_JSON = json.dumps(CRM_RECORDS, indent=1)
