import sqlite3
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "mq-mcp"))

import codegraph_lookup as cg


def _repo_with_graph(tmp_path: Path) -> Path:
    repo = tmp_path / "repo"
    dbdir = repo / ".codegraph"
    dbdir.mkdir(parents=True)
    conn = sqlite3.connect(dbdir / "codegraph.db")
    # Column names as CodeGraph creates them (checked in 1.0.1, 1.5.0 and 1.6.7).
    conn.execute(
        "CREATE TABLE nodes (id TEXT PRIMARY KEY, name TEXT, kind TEXT, file_path TEXT,"
        " start_line INTEGER, end_line INTEGER)"
    )
    conn.execute("CREATE TABLE edges (source TEXT, target TEXT, kind TEXT)")
    conn.executemany(
        "INSERT INTO nodes VALUES (?, ?, ?, ?, ?, ?)",
        [
            ("n1", "BridgetContext", "class", "mq-mcp/bridget_context.py", 36, 200),
            ("n2", "main", "function", "mq-mcp/bridge.py", 1, 20),
            ("n3", "helper", "function", "mq-mcp/bridge.py", 21, 30),
        ],
    )
    conn.executemany(
        "INSERT INTO edges VALUES (?, ?, ?)",
        [("n2", "n1", "calls"), ("n2", "n3", "calls")],
    )
    conn.commit()
    conn.close()
    return repo


def test_symbol_lookup_reads_codegraph_db(tmp_path):
    repo = _repo_with_graph(tmp_path)

    rows = cg.symbol_lookup(repo, "Bridget")

    assert rows[0]["name"] == "BridgetContext"
    assert rows[0]["file"] == "mq-mcp/bridget_context.py"


def test_dependency_lookup_reads_edges(tmp_path):
    repo = _repo_with_graph(tmp_path)

    deps = cg.dependency_lookup(repo, "mq-mcp/bridge.py")

    assert deps == {"imports": ["mq-mcp/bridget_context.py"], "imported_by": []}


def test_dependency_lookup_reads_reverse_edges(tmp_path):
    repo = _repo_with_graph(tmp_path)

    deps = cg.dependency_lookup(repo, "mq-mcp/bridget_context.py")

    assert deps == {"imports": [], "imported_by": ["mq-mcp/bridge.py"]}


def test_hotspots_counts_edge_endpoints(tmp_path):
    repo = _repo_with_graph(tmp_path)

    rows = cg.hotspots(repo)

    # The edge inside bridge.py is not counted.
    assert rows == [
        {"file": "mq-mcp/bridge.py", "edges": 1},
        {"file": "mq-mcp/bridget_context.py", "edges": 1},
    ]


def test_unknown_schema_is_reported(tmp_path, capsys):
    repo = _repo_with_graph(tmp_path)
    conn = sqlite3.connect(repo / ".codegraph" / "codegraph.db")
    conn.execute("DROP TABLE edges")
    conn.commit()
    conn.close()

    assert cg.dependency_lookup(repo, "mq-mcp/bridge.py") == {"imports": [], "imported_by": []}
    assert cg.hotspots(repo) == []
    assert "CodeGraph query failed" in capsys.readouterr().err
