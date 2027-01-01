# DocuBridge MCP

A read-only Model Context Protocol (MCP) server that gives AI assistants structured access to NexaDesk documentation.

## Overview

DocuBridge MCP lets an AI assistant search documentation, discover document headings, read one section, or read a full document through four focused MCP tools.

The project uses a local JSON search index and communicates through the MCP standard input/output (stdio) transport.

## Features

- Weighted full-text search over document titles, headings, and body.
- Light stemming, general synonyms, a small typo fallback, and a relevance check so uncovered questions return no results.
- Snippets with one line of context and no Markdown noise.
- Section listing with heading levels, and reading of one section without loading the full document.
- Optional path filter on search to limit results to one document or folder.
- Read-only access with no document modification tools.
- Shared path validation that restricts access to the `docs` directory.
- Index freshness check based on a hash of all docs files.
- Two evaluation datasets: a development set and a held-out set with no-answer questions.
- Automated tests, including a real stdio MCP client test.

## Available Tools

| Tool | Purpose |
|---|---|
| `search_docs(query, limit, path?)` | Finds relevant documents and returns titles, paths, and short snippets. |
| `list_sections(path)` | Returns Markdown headings with their levels from one document. |
| `read_section(path, heading)` | Returns one named section from one document. |
| `read_doc(path)` | Retrieves the complete contents of one document. |

## Project Structure

```text
docubridge-mcp-server/
├── .github/workflows/ci.yml
├── docs/
├── eval/
│   ├── questions.json
│   ├── heldout_questions.json
│   └── run_eval.py
├── index/
│   ├── build_index.py
│   └── docs_index.json
├── server/
│   ├── docs.py
│   ├── text.py
│   ├── main.py
│   └── tools/
│       ├── search_docs.py
│       ├── read_doc.py
│       └── list_sections.py
├── tests/
│   ├── test_search_docs.py
│   ├── test_read_doc.py
│   ├── test_list_sections.py
│   ├── test_index.py
│   └── test_mcp_server.py
├── debug_client.py
├── pyproject.toml
├── requirements.txt
└── README.md
```

## Requirements

- Python 3.10+
- An MCP-compatible client

## Installation

```bash
git clone https://github.com/rabeesa-khan/docubridge-mcp-server.git
cd docubridge-mcp-server
python -m venv .venv
```

Activate the virtual environment:

```powershell
.venv\Scripts\Activate.ps1
```

```bash
source .venv/bin/activate
```

Install the package with test tools:

```bash
pip install -e ".[dev]"
```

This installs a `docubridge-mcp` command and the pinned `mcp==2.3.0` dependency.

## Build the Documentation Index

```bash
python index/build_index.py
```

Run this command again after you change any file in `docs/`. The index stores a hash of the docs and a build time. If you forget, the evaluation tests report a stale index.

## Run the MCP Server

```bash
python -m server.main
```

The server uses stdio transport and is intended to be launched by an MCP-compatible client.

## Client Configuration

Use the full path to the Python interpreter in your virtual environment.

Claude Desktop (`claude_desktop_config.json`):

```json
{
  "mcpServers": {
    "docubridge": {
      "command": "/path/to/docubridge-mcp-server/.venv/bin/python",
      "args": ["-m", "server.main"]
    }
  }
}
```

Cursor (`.cursor/mcp.json`):

```json
{
  "mcpServers": {
    "docubridge": {
      "command": "/path/to/docubridge-mcp-server/.venv/bin/python",
      "args": ["-m", "server.main"]
    }
  }
}
```

VS Code (`.vscode/mcp.json`):

```json
{
  "servers": {
    "docubridge": {
      "type": "stdio",
      "command": "/path/to/docubridge-mcp-server/.venv/bin/python",
      "args": ["-m", "server.main"]
    }
  }
}
```

You can also use the `docubridge-mcp` command instead of `python -m server.main`. On Windows, use `.venv\Scripts\python.exe`.

## Evaluation

Run both datasets and the quality gates:

```bash
python -m eval.run_eval
```

Run only one dataset:

```bash
python -m eval.run_eval --dataset heldout
```

The script reports Recall@1, Recall@3, Recall@5, MRR, no-answer accuracy, snippet clean rate, latency, and a top-1 breakdown per document. It exits with code 1 when the held-out set fails a gate: Recall@3 below 90%, MRR below 0.80, or no-answer accuracy below 100%.

### Current Evaluation Results

| Dataset | Questions | Recall@1 | Recall@3 | Recall@5 | MRR | No-answer accuracy |
|---|---:|---:|---:|---:|---:|---:|
| Development (`eval/questions.json`) | 15 | 86.67% | 100.00% | 100.00% | 0.9333 | n/a |
| Held-out (`eval/heldout_questions.json`) | 53 (48 answerable, 5 no-answer) | 97.92% | 100.00% | 100.00% | 0.9896 | 100.00% |

Snippet clean rate is 100% on both sets. Search latency is about 2 to 3 ms per query after the index is cached (measured on a local machine; check your own machine).

The held-out set has 53 questions written from the documentation text. It is the primary measure. The 15-question development set is small and was used to tune synonyms. Do not treat a high score as proof of performance on other questions about other topics.

## Running Tests

```bash
python -m pytest -v
```

The test suite covers all four tools, invalid inputs, path traversal, search edge cases (stop words, unknown topics, typos, synonyms, path filters, snippets), index freshness, and one real stdio MCP client call for every tool.

Use `python debug_client.py` for a manual smoke test of the stdio server.

## Design Decisions

### Why Four Focused Tools?

Search, section discovery, section reading, and full retrieval have separate responsibilities. `read_section` lets an assistant answer from one heading and saves context on long documents.

### Why Read-Only Access?

The server is designed for documentation retrieval and does not expose tools to modify or delete source documents.

### Why a Local Index?

A local JSON index keeps retrieval independent of external search services. The index stores tokenized fields and a source hash so search does not re-tokenize documents and can detect stale data.

### Why Ranking Without Special Cases?

No tool or document is hard-coded in the ranking. Relevance comes from field weights, BM25 term frequency, and a coverage check. Synonym groups and stop words are general English lists. This keeps results honest on held-out questions.

## Future Improvements

- Grow the held-out set and add multi-document answer questions.
- Measure tool-selection accuracy with real MCP clients.
- Add sections inside folders of nested Markdown files if the docs grow.
- Add a ranking comparison report before any ranking change.

## Tech Stack

- Python
- Model Context Protocol (MCP)
- JSON
- Markdown
- Pytest
- GitHub Actions

---

Built as a practical project exploring MCP tool design, documentation retrieval, and evaluation.
