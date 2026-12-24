# DocuBridge MCP

A read-only Model Context Protocol (MCP) server that gives AI assistants structured access to NexaDesk documentation.

## Overview

DocuBridge MCP allows an AI assistant to search documentation, retrieve complete documents, and explore document headings through three focused MCP tools.

The project uses a local JSON search index and communicates through the MCP standard input/output (stdio) transport.

## Features

- Search local Markdown documentation.
- Retrieve a document using its exact relative path.
- List headings without retrieving the entire document.
- Read-only access with no document modification tools.
- Path validation to restrict access to the docs directory.
- A 15-question evaluation dataset.

## Available Tools

| Tool | Purpose |
|---|---|
| `search_docs(query, limit)` | Finds relevant documents and returns titles, paths, and snippets. |
| `read_doc(path)` | Retrieves the complete contents of one document. |
| `list_sections(path)` | Returns Markdown headings from one document. |

## Project Structure

```text
docubridge-mcp-server/
├── docs/
├── eval/
│   ├── questions.json
│   └── run_eval.py
├── index/
│   ├── build_index.py
│   └── docs_index.json
├── server/
│   ├── main.py
│   └── tools/
│       ├── search_docs.py
│       ├── read_doc.py
│       └── list_sections.py
├── requirements.txt
└── README.md
```

## Requirements

- Python 3.10+
- pip
- An MCP-compatible client

## Installation

Clone the repository:

```bash
git clone YOUR_REPOSITORY_URL
cd docubridge-mcp-server
```

Create a virtual environment:

```powershell
python -m venv .venv
.venv\Scripts\Activate.ps1
```

Install dependencies:

```powershell
pip install -r requirements.txt
```

## Build the Documentation Index

```powershell
python index/build_index.py
```

## Run the MCP Server

```powershell
python -m server.main
```

The server uses stdio transport and is intended to be launched by an MCP-compatible client.

## Evaluation

Run:

```powershell
python -m eval.run_eval
```

The current evaluation dataset contains 15 questions mapped to expected documentation files.

### Current Results

| Metric | Result |
|---|---:|
| Recall@1 | 100.00% |
| Recall@3 | 100.00% |
| Recall@5 | 100.00% |
| MRR | 1.0000 |

These results apply only to the current 15-question dataset and do not guarantee the same performance on unseen queries.

## Design Decisions

### Why three focused tools?

Search, retrieval, and section discovery have separate responsibilities. This gives each tool a clear purpose and helps an AI assistant select the appropriate action.

### Why read-only access?

The server is designed for documentation retrieval and does not expose tools to modify or delete source documents.

### Why a local index?

A local JSON index keeps retrieval independent of external search services.

## Future Improvements

- Expand the evaluation dataset.
- Test against unseen queries.
- Improve ranking and snippet quality.
- Add automated tests for invalid paths.
- Evaluate tool selection with different MCP clients.

## Tech Stack

- Python
- Model Context Protocol (MCP)
- JSON
- Markdown
- Git and GitHub

---

Built as a practical project exploring MCP tool design, documentation retrieval, and evaluation.