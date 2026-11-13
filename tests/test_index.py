"""Regression tests for the code index (GitHub issue #1).

Re-indexing a file that shrank, emptied, or was deleted must not leave
stale chunks behind — query() should never return code that is no longer
in the tree.
"""

from pathlib import Path

from recall.memory.index import CodeIndex


def _chunks_for(idx: CodeIndex, rel: str) -> list[str]:
    return idx._collection.get(where={"file": rel})["ids"]


def _write(path: Path, lines: int) -> None:
    path.write_text("\n".join(f"line {i}" for i in range(lines)) + "\n")


def test_reindex_shrunk_file_drops_stale_chunks(tmp_path):
    repo = tmp_path / "repo"
    repo.mkdir()
    f = repo / "mod.py"
    _write(f, 300)
    idx = CodeIndex(tmp_path / "chroma")
    assert idx.index_file(f, repo) == 3
    assert len(_chunks_for(idx, "mod.py")) == 3

    _write(f, 100)
    assert idx.index_file(f, repo) == 1
    assert _chunks_for(idx, "mod.py") == ["mod.py::0"]


def test_reindex_emptied_file_drops_chunks(tmp_path):
    repo = tmp_path / "repo"
    repo.mkdir()
    f = repo / "mod.py"
    _write(f, 250)
    idx = CodeIndex(tmp_path / "chroma")
    assert idx.index_file(f, repo) == 3

    f.write_text("")
    assert idx.index_file(f, repo) == 0
    assert _chunks_for(idx, "mod.py") == []


def test_index_files_drops_chunks_of_deleted_file(tmp_path):
    repo = tmp_path / "repo"
    repo.mkdir()
    f = repo / "mod.py"
    _write(f, 250)
    idx = CodeIndex(tmp_path / "chroma")
    assert idx.index_file(f, repo) == 3

    f.unlink()
    assert idx.index_files(repo, ["mod.py"]) == 0
    assert _chunks_for(idx, "mod.py") == []
