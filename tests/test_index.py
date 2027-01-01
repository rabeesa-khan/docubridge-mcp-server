import json

import server.docs as docs_module
from server.docs import compute_source_hash, doc_files, index_is_stale


def test_index_is_fresh():
    assert index_is_stale() is False


def test_index_source_hash_matches_docs():
    data = json.loads(docs_module.INDEX_FILE.read_text(encoding="utf-8"))

    assert data["source_hash"] == compute_source_hash(doc_files())


def test_index_lists_every_document_with_tokens():
    data = json.loads(docs_module.INDEX_FILE.read_text(encoding="utf-8"))
    indexed_paths = {document["path"] for document in data["documents"]}
    expected_paths = {f"docs/{path.name}" for path in doc_files()}

    assert indexed_paths == expected_paths

    for document in data["documents"]:
        assert set(document["tokens"]) == {"title", "headings", "body"}
        assert document["tokens"]["body"]


def test_stale_detection_for_old_index(monkeypatch, tmp_path):
    old_index = tmp_path / "docs_index.json"
    old_index.write_text(json.dumps([{"path": "docs/billing.md"}]), encoding="utf-8")
    monkeypatch.setattr(docs_module, "INDEX_FILE", old_index)

    assert index_is_stale() is True


def test_stale_detection_for_missing_index(monkeypatch, tmp_path):
    monkeypatch.setattr(docs_module, "INDEX_FILE", tmp_path / "missing.json")

    assert index_is_stale() is True
