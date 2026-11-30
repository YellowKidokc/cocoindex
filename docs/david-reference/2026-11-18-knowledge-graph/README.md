# Knowledge-graph reference handoff — November 18, 2026

David asked to park these references in CocoIndex, then return to the paper/atom/API-battery work. This is a reference packet, not a new graph implementation.

[Open screenshot gallery](index.html) · [Read supplied transcript](second-brain-video-transcript.txt) · [Copy receipt](COPY_RECEIPT.json)

## What David is considering

Use the visual branching/rings idea for the Theophysics knowledge graph. “God Is” could be a prominent center/root or outer framing node; David has not settled its screen position. Clicking into branches should reveal the relevant structure and work, eventually reaching papers, atoms, claims, evidence, proof receipts and source passages.

The screenshots demonstrate multiple arrangements of the same collection: concentric rings, force/cluster layout, expanded neighborhoods, and focus on one selected branch while dimming everything else. Useful controls include search, layout switching, show/hide labels, expand/collapse and adjustable node spacing. Preserve object identity and relationships when switching views.

The screenshots themselves show the video's ARMS-style organization: Applications, Routines, Memory, Skills, with a central CLAUDE.MD node. That is the creator's scheme; adapt the interaction to David's data rather than renaming his corpus into those categories.

## Distinctions to preserve

- Visual center, ring radius and branch position are display choices. They do not assign proof, canon, or derivation status.
- God-grounded premises and the source's actual dependency claims should remain explicit and versioned. A visual edge is not automatically a proved entailment.
- A paper can reference many atoms; a reusable atom can occur in more than one paper. A folder-membership edge differs from a source citation, a support relation or a derivation.
- The recently inspected **ten parallel spines** were ten rival worldview models. The Ten Laws and the API processing battery are separate structures. David's phrase “the ten things” should be reconciled against the intended branch set before implementing a fixed ten-branch root.
- FIS/battery task completion belongs to processing records and receipts, independently of the intellectual graph. Link them, but do not use a green task checkbox as proof of a claim.
- The public reading graph must not expose private review material merely because a reference exists in the internal graph.

## Transcript ideas worth retaining

The supplied video describes deterministic query routing: extract useful search terms, score an existing index, retrieve a relevant file section, follow pointers when necessary, and provide that smaller context to a model. This is useful as a design hypothesis to evaluate against the existing retrieval work.

The transcript mentions `brain.js`, QMD, Gbrain and Graphify. No `brain.js` source or companion PDF was attached, and those named projects were not downloaded or researched during this intake. The video's performance/cost claims have not been independently reproduced. The saved TXT is a transcript, not an executable script or an instruction to install those projects.

## Existing CocoIndex starting point

The existing example is at:

```text
D:\GitHub\cocoindex\examples\theophysics_knowledge_graph
```

Its repository-rendered architecture is captured in the
[knowledge graph mind map](../../../examples/theophysics_knowledge_graph/KNOWLEDGE_GRAPH_MIND_MAP.md).
That map separates witness domains, knowledge objects, typed relationships,
processing, governance, and operational records, and labels the current
implementation boundary.

Its current README describes mixed-document ingestion, graph records and relationships, an exporter, and `viewer.html` with force/dagre/concentric/grid layouts, filters, neighborhood inspection and export. It also documents a seed fallback. This intake confirmed the files and read that README; it did not run Neo4j, extraction, a paid model, or a new full-corpus index. A fallback viewer is not a live corpus result.

Future work should inspect and extend that example before creating a competing graph application. Keep changes example-local; do not change CocoIndex core or root dependencies for a visualization experiment. Check current branch/ownership, source contracts and live services before a build.

## Suggested next experiment — when we return

Use a small, source-linked dataset that includes a declared God Is/root record, one reviewed branch set, one paper and its native atom/ledger references. Show rings and clusters as two views over those same IDs. Clicking a record should reveal its source and status; returning to the paper should select the exact paragraph. Then check readability, source navigation and performance with a realistic larger sample.

The first step is deciding what the rings/branches represent, rather than copying the screenshot's node count or assuming its geometry supplies a new derivation.

## Preservation

Four screenshots retain their original filenames under `images/`. The attached transcript is copied to `second-brain-video-transcript.txt`. `COPY_RECEIPT.json` records original paths, sizes, SHA-256 and verified destinations. `copy_references.py` can repeat that preservation check and rebuild the static gallery; it is our intake helper, not the video's `brain.js`.

All originals remain in place. No files were moved, no index was rebuilt, and nothing was committed or published by this intake.
