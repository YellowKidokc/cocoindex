# Theophysics Knowledge Graph

This CocoIndex example incrementally extracts a provenance-preserving concept graph from a mixed document vault, writes it to Neo4j, and exports Cytoscape.js JSON. It accepts Markdown, HTML, plain text, DOCX, and PDF files. LLM work is memoized per document; changing `LLM_MODEL` invalidates the extraction cache.

See the [knowledge graph mind map](KNOWLEDGE_GRAPH_MIND_MAP.md) for the wider architecture: witness domains, papers and atoms, evidence, typed relationships, processing, governance, and operational receipts. The map marks which parts are implemented today and which remain design targets.

The included viewer also contains a built-in Ten Laws fallback, so opening `viewer.html` directly shows a useful graph even before Neo4j or the LLM pipeline has run. The seed is a supplied conceptual reference, not an empirical validation of the mappings.

## Run the example

1. Start Neo4j:

   ```sh
   docker run -d --name cocoindex-neo4j -p 7474:7474 -p 7687:7687 -e NEO4J_AUTH=neo4j/cocoindex neo4j:5.26-community
   ```

2. Copy `.env.example` to `.env`, set `OPENAI_API_KEY`, and optionally change `LLM_MODEL` or `SOURCE_DIR`.

3. Install this example from its directory:

   ```sh
   pip install -e .
   ```

4. Build or update the graph:

   ```sh
   cocoindex update main
   ```

   A no-change rerun reuses the memoized structured extraction and makes zero LLM calls. Edit one source file and only that document is re-extracted before the shared graph is reconciled.

5. Export the database:

   ```sh
   python export_cytoscape.py
   ```

   This writes `export/cytoscape_graph.json` and `export/cytoscape_style.json`. If Neo4j is unavailable or empty, the exporter intentionally uses `seed/ten_laws.json`, which makes export and viewer development possible offline.

6. Open `viewer.html`. Direct `file://` opening uses the embedded seed because browsers normally block adjacent JSON fetches. To load exported JSON, serve the folder with any static server, for example:

   ```sh
   python -m http.server 8000
   ```

   Then visit `http://localhost:8000/viewer.html`.

7. To process the real vault, set `SOURCE_DIR` to its absolute path and run `cocoindex update main` again.

## Graph model

- `Document`: relative filename, title, summary, domain, and optional Law number.
- `Entity`: deduplicated concept name and inferred display type.
- `RELATIONSHIP`, `DERIVES_FROM`, and `ISOMORPHIC_TO`: entity-to-entity edges with predicate and confidence.
- `MENTION`: document-to-entity provenance.
- `CITES`: document-to-document links resolved against extracted titles or filenames.

The `Law`, `SpiritualTerm`, and `Axiom` record schemas are included for extensions that promote reviewed entities into typed canonical nodes. LLM extraction itself writes only `Document` and `Entity` nodes; it does not automatically canonize a proposed mapping.

## Viewer controls

The vanilla-JavaScript viewer supports force-directed, dagre, concentric, and grid layouts; node/edge/domain/Law filters; neighborhood search; node and edge details; and PNG, SVG, or JSON export. It is responsive and follows the operating system light/dark preference.
