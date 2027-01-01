# DocuBridge MCP — Tool Contracts

## 1. search_docs

**Purpose:** Search the local NexaDesk documentation and find relevant documents.

**Input:**
- query: string — the user's search terms.
- limit: integer — maximum number of results; default 5, maximum 10.
- path: string, optional — restrict results to one document (for example `docs/billing.md`) or one folder (for example `docs`).

**Output:**
A list of matching documents containing:
- title
- path
- snippet

**Rules:**
- Search is case-insensitive.
- Return the most relevant matches first.
- Never return the complete document through search.
- Return no more than 10 results.
- Return an empty list when no matches are found.
- A snippet is one short plain-text passage with one line of context. It contains no Markdown formatting.

## 2. read_doc

**Purpose:** Read the complete contents of one document when its exact path is known.

**Input:**
- path: string — exact relative path inside the docs folder.

**Output:**
- title
- path
- content

**Rules:**
- Only read Markdown documents inside the docs folder.
- Reject paths that attempt to access files outside the docs folder.
- Return a clear error if the document does not exist.
- Never modify the document.

## 3. list_sections

**Purpose:** List the headings and sections inside one document.

**Input:**
- path: string — exact relative path inside the docs folder.

**Output:**
- title
- path
- sections: list of objects with `level` (1 to 6) and `title`.

**Rules:**
- Extract Markdown headings beginning with #.
- Preserve their original order.
- Only access documents inside the docs folder.
- Return a clear error if the document does not exist.
- Never modify the document.

## 4. read_section

**Purpose:** Read one named section of a document without loading the complete document.

**Input:**
- path: string — exact relative path inside the docs folder.
- heading: string — heading text from list_sections.

**Output:**
- title
- path
- heading
- level
- content

**Rules:**
- Match the heading text without regard to case, surrounding spaces, or leading numbering.
- A partial heading name is accepted when it matches exactly one section.
- Return a clear error with the available section names when the heading is not found.
- Only access documents inside the docs folder.

## Global Security Rules

- All four tools are read-only.
- No document creation, editing, or deletion.
- No access outside the docs directory.
- Search results must contain short snippets, not entire documents.
- Invalid paths and invalid limits must be handled safely.
