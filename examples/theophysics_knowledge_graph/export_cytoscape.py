"""Export the Neo4j graph, or the bundled seed graph, as Cytoscape.js JSON."""

from __future__ import annotations

import json
import os
import pathlib
import re
from typing import Any

from dotenv import load_dotenv
from neo4j import GraphDatabase

load_dotenv()
BASE_DIR = pathlib.Path(__file__).parent


def _slug(value: str) -> str:
    return re.sub(r"[^a-z0-9]+", "_", value.casefold()).strip("_") or "node"


def _seed_elements() -> dict[str, list[dict[str, Any]]]:
    seed = json.loads((BASE_DIR / "seed" / "ten_laws.json").read_text(encoding="utf-8"))
    nodes: list[dict[str, Any]] = []
    edges: list[dict[str, Any]] = []
    for law in seed["laws"]:
        law_id = f"law_{law['number']}"
        nodes.append(
            {
                "data": {
                    "id": law_id,
                    "label": law["physics_name"],
                    "type": "law",
                    "domain": "theophysics",
                    "law_number": law["number"],
                    "theology_pair": law["theology_name"],
                    "symmetry": law["symmetry"],
                    "asymmetric": law["asymmetric"],
                },
                "classes": "law",
            }
        )
        for term in law["terms"]:
            term_id = f"term_{law['number']}_{_slug(term['term'])}"
            data = {
                "id": term_id,
                "label": term["term"],
                "type": "spiritual_term",
                "domain": "theology",
                "law_number": law["number"],
                **{k: v for k, v in term.items() if v is not None},
            }
            nodes.append(
                {"data": data, "classes": f"spiritual_term {term['direction']}"}
            )
            edges.append(
                {
                    "data": {
                        "id": f"e{len(edges) + 1}",
                        "source": law_id,
                        "target": term_id,
                        "relationship": "derives_from",
                        "label": "derives",
                        "confidence": 1.0,
                    },
                    "classes": "derives_from",
                }
            )
            if not law["asymmetric"]:
                edges.append(
                    {
                        "data": {
                            "id": f"e{len(edges) + 1}",
                            "source": term_id,
                            "target": law_id,
                            "relationship": "isomorphic_to",
                            "label": "symmetry",
                            "confidence": 1.0,
                        },
                        "classes": "isomorphic_to",
                    }
                )
    return {"nodes": nodes, "edges": edges}


def _neo4j_elements() -> dict[str, list[dict[str, Any]]]:
    driver = GraphDatabase.driver(
        os.environ.get("NEO4J_URI", "bolt://localhost:7687"),
        auth=(
            os.environ.get("NEO4J_USER", "neo4j"),
            os.environ.get("NEO4J_PASSWORD", "cocoindex"),
        ),
        connection_timeout=2,
        max_transaction_retry_time=0,
    )
    try:
        records, _, _ = driver.execute_query(
            "MATCH (n) OPTIONAL MATCH (n)-[r]->(m) RETURN collect(DISTINCT n) AS nodes, collect(DISTINCT {r:r, source:n, target:m}) AS links",
            database_=os.environ.get("NEO4J_DATABASE", "neo4j"),
        )
        if not records:
            return {"nodes": [], "edges": []}
        raw = records[0]
        nodes = []
        id_by_element: dict[str, str] = {}
        for index, node in enumerate(raw["nodes"]):
            props = dict(node)
            label = (
                props.get("value")
                or props.get("title")
                or props.get("term")
                or props.get("physics_name")
                or props.get("id")
                or f"node {index + 1}"
            )
            node_type = next(iter(node.labels), "general").casefold()
            node_id = f"{node_type}_{_slug(str(props.get('filename') or props.get('value') or props.get('id') or label))}"
            id_by_element[node.element_id] = node_id
            nodes.append(
                {
                    "data": {"id": node_id, "label": label, "type": node_type, **props},
                    "classes": node_type,
                }
            )
        edges = []
        for item in raw["links"]:
            rel, source, target = item["r"], item["source"], item["target"]
            if rel is None or target is None:
                continue
            props = dict(rel)
            relationship = rel.type.casefold()
            edges.append(
                {
                    "data": {
                        "id": f"e{len(edges) + 1}",
                        "source": id_by_element[source.element_id],
                        "target": id_by_element[target.element_id],
                        "relationship": relationship,
                        "label": props.get("predicate", relationship),
                        **props,
                    },
                    "classes": relationship,
                }
            )
        return {"nodes": nodes, "edges": edges}
    finally:
        driver.close()


STYLE = [
    {
        "selector": "node",
        "style": {
            "label": "data(label)",
            "font-size": 11,
            "color": "#e5e7eb",
            "text-outline-color": "#111827",
            "text-outline-width": 2,
            "background-color": "#64748b",
        },
    },
    {
        "selector": "node.law",
        "style": {
            "shape": "hexagon",
            "width": 72,
            "height": 72,
            "background-color": "#7c3aed",
        },
    },
    {
        "selector": "node.law[domain = 'physics']",
        "style": {"background-color": "#2563eb"},
    },
    {
        "selector": "node.law[domain = 'theology']",
        "style": {"background-color": "#d4a017"},
    },
    {"selector": "node.spiritual_term", "style": {"shape": "ellipse"}},
    {"selector": "node.constructive", "style": {"background-color": "#16a34a"}},
    {"selector": "node.destructive", "style": {"background-color": "#dc2626"}},
    {
        "selector": "node.physics_concept",
        "style": {"shape": "diamond", "background-color": "#2563eb"},
    },
    {
        "selector": "node.scripture",
        "style": {"shape": "round-rectangle", "background-color": "#d4a017"},
    },
    {
        "selector": "node.equation",
        "style": {"shape": "rectangle", "background-color": "#6b7280"},
    },
    {
        "selector": "node.person",
        "style": {"shape": "triangle", "background-color": "#94a3b8"},
    },
    {
        "selector": "edge",
        "style": {
            "curve-style": "bezier",
            "target-arrow-shape": "triangle",
            "width": "mapData(confidence, 0, 1, 1, 6)",
            "line-color": "#64748b",
            "target-arrow-color": "#64748b",
            "label": "data(label)",
            "font-size": 8,
            "color": "#cbd5e1",
        },
    },
    {
        "selector": "edge.derives_from",
        "style": {"line-color": "#3b82f6", "target-arrow-color": "#3b82f6"},
    },
    {
        "selector": "edge.isomorphic_to",
        "style": {"line-color": "#a855f7", "target-arrow-color": "#a855f7"},
    },
    {
        "selector": "edge[relationship = 'opposes']",
        "style": {"line-color": "#ef4444", "target-arrow-color": "#ef4444"},
    },
    {
        "selector": "edge.cites",
        "style": {
            "line-color": "#9ca3af",
            "target-arrow-color": "#9ca3af",
            "line-style": "dashed",
        },
    },
    {"selector": ".faded", "style": {"opacity": 0.12}},
    {
        "selector": ".highlighted",
        "style": {"border-width": 5, "border-color": "#f8fafc", "z-index": 999},
    },
]


def main() -> None:
    output_dir = pathlib.Path(os.environ.get("EXPORT_DIR", "./export"))
    if not output_dir.is_absolute():
        output_dir = BASE_DIR / output_dir
    output_dir.mkdir(parents=True, exist_ok=True)
    try:
        elements = _neo4j_elements()
        if not elements["nodes"]:
            raise RuntimeError("Neo4j graph is empty")
        source = "Neo4j"
    except Exception as error:
        print(f"Neo4j unavailable ({error}); exporting bundled seed graph.")
        elements = _seed_elements()
        source = "seed/ten_laws.json"
    (output_dir / "cytoscape_graph.json").write_text(
        json.dumps({"elements": elements}, indent=2, ensure_ascii=False),
        encoding="utf-8",
    )
    (output_dir / "cytoscape_style.json").write_text(
        json.dumps(STYLE, indent=2), encoding="utf-8"
    )
    print(
        f"Exported {len(elements['nodes'])} nodes and {len(elements['edges'])} edges from {source} to {output_dir}"
    )


if __name__ == "__main__":
    main()
