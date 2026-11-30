"""Incremental Theophysics document-to-Neo4j knowledge graph pipeline."""

from __future__ import annotations

import asyncio
import io
import json
import os
import pathlib
import re
from collections.abc import AsyncIterator
from dataclasses import dataclass
from typing import Any, Literal, cast

import docx
import fitz
import instructor
import litellm
from dotenv import load_dotenv
from pydantic import BaseModel, Field

import cocoindex as coco
from cocoindex.connectors import localfs, neo4j
from cocoindex.resources.file import PatternFilePathMatcher
from cocoindex.resources.id import generate_id

load_dotenv()
litellm.drop_params = True

KG_DB = coco.ContextKey[neo4j.ConnectionFactory]("theophysics_kg_db")
LLM_MODEL = coco.ContextKey[str]("theophysics_llm_model", detect_change=True)
SEED_FILE = pathlib.Path(__file__).parent / "seed" / "ten_laws.json"


@coco.lifespan
async def coco_lifespan(builder: coco.EnvironmentBuilder) -> AsyncIterator[None]:
    connection = neo4j.ConnectionFactory(
        uri=os.environ.get("NEO4J_URI", "bolt://localhost:7687"),
        auth=(
            os.environ.get("NEO4J_USER", "neo4j"),
            os.environ.get("NEO4J_PASSWORD", "cocoindex"),
        ),
        database=os.environ.get("NEO4J_DATABASE", "neo4j"),
    )
    builder.provide(KG_DB, connection)
    builder.provide(LLM_MODEL, os.environ.get("LLM_MODEL", "openai/gpt-4o-mini"))
    yield
    await connection.close()


@dataclass
class Document:
    filename: str
    title: str
    summary: str
    domain: str
    law_number: int | None


@dataclass
class Entity:
    value: str
    entity_type: str


@dataclass
class Law:
    number: int
    physics_name: str
    theology_name: str
    symmetry: int


@dataclass
class SpiritualTerm:
    term: str
    greek: str | None
    law_number: int
    direction: str
    equation: str | None


@dataclass
class Axiom:
    id: str
    statement: str
    domain: str


@dataclass
class GraphEdge:
    id: int
    predicate: str
    confidence: float


@dataclass
class CitationEdge:
    id: int
    cited_title: str


class DocumentSummary(BaseModel):
    title: str
    summary: str
    domain: Literal["physics", "theology", "mathematics", "theophysics", "general"]
    law_number: int | None = Field(default=None, ge=1, le=10)
    key_concepts: list[str] = Field(default_factory=list)


class ExtractedTriple(BaseModel):
    subject: str
    predicate: str
    object: str
    confidence: float = Field(ge=0, le=1)


class ExtractedCitation(BaseModel):
    cited_title: str


class ExtractionResult(BaseModel):
    summary: DocumentSummary
    triples: list[ExtractedTriple] = Field(default_factory=list)
    citations: list[ExtractedCitation] = Field(default_factory=list)


@dataclass
class Triple:
    subject: str
    predicate: str
    object: str
    confidence: float


@dataclass
class ExtractedDoc:
    filename: str
    title: str
    concepts: list[str]
    triples: list[Triple]
    citations: list[str]


@coco.fn
async def declare_seed_nodes(
    law_table: neo4j.TableTarget[Law],
    spiritual_term_table: neo4j.TableTarget[SpiritualTerm],
) -> None:
    seed = json.loads(SEED_FILE.read_text(encoding="utf-8"))
    declared_terms: set[str] = set()
    for law in seed["laws"]:
        law_table.declare_record(
            row=Law(
                number=law["number"],
                physics_name=law["physics_name"],
                theology_name=law["theology_name"],
                symmetry=law["symmetry"],
            )
        )
        for term in law["terms"]:
            if term["term"] in declared_terms:
                continue
            declared_terms.add(term["term"])
            spiritual_term_table.declare_record(
                row=SpiritualTerm(
                    term=term["term"],
                    greek=term["greek"],
                    law_number=law["number"],
                    direction=term["direction"],
                    equation=term["equation"],
                )
            )


EXTRACTION_PROMPT = """\
Extract a compact, evidence-bound knowledge graph from this Theophysics research document.
Classify its domain, identify a related Law only when explicit, summarize it in 1-2 sentences,
and return salient triples with confidence. Prefer predicates such as derives_from,
is_isomorphic_to, opposes, requires, and implies. Extract document citations by title or
filename. Do not turn analogy into proof and do not invent citations.
"""


def _frontmatter_title(text: str) -> str | None:
    if not text.startswith("---"):
        return None
    match = re.search(r"(?mi)^title:\s*[\"']?(.*?)[\"']?\s*$", text[:4000])
    return match.group(1).strip() if match else None


def _extract_text(data: bytes, suffix: str) -> str:
    if suffix in {".md", ".markdown", ".html", ".txt"}:
        return data.decode("utf-8", errors="replace")
    if suffix == ".docx":
        document = docx.Document(io.BytesIO(data))
        return "\n".join(p.text for p in document.paragraphs if p.text.strip())
    if suffix == ".pdf":
        with fitz.open(stream=data, filetype="pdf") as document:
            return "\n".join(page.get_text() for page in document)
    raise ValueError(f"Unsupported document extension: {suffix}")


@coco.fn(memo=True)
async def extract_document(content: str, source_title: str | None) -> ExtractionResult:
    client = cast(
        instructor.AsyncInstructor,
        instructor.from_litellm(litellm.acompletion, mode=instructor.Mode.JSON),
    )
    result = await client.chat.completions.create(
        model=coco.use_context(LLM_MODEL),
        response_model=ExtractionResult,
        messages=[
            {"role": "system", "content": EXTRACTION_PROMPT},
            {
                "role": "user",
                "content": f"Preferred source title: {source_title or 'none'}\n\n{content}",
            },
        ],
    )
    validated = ExtractionResult.model_validate(result.model_dump())
    if source_title:
        validated.summary.title = source_title
    return validated


@coco.fn(memo=True)
async def process_file(
    file: localfs.File,
    filename: str,
    document_table: neo4j.TableTarget[Document],
) -> ExtractedDoc:
    content = _extract_text(await file.read(), file.file_path.path.suffix.lower())
    result = await extract_document(content, _frontmatter_title(content))
    summary = result.summary
    document_table.declare_record(
        row=Document(
            filename=filename,
            title=summary.title,
            summary=summary.summary,
            domain=summary.domain,
            law_number=summary.law_number,
        )
    )
    return ExtractedDoc(
        filename=filename,
        title=summary.title,
        concepts=summary.key_concepts,
        triples=[
            Triple(
                t.subject.strip(),
                t.predicate.strip().lower(),
                t.object.strip(),
                t.confidence,
            )
            for t in result.triples
        ],
        citations=[
            c.cited_title.strip() for c in result.citations if c.cited_title.strip()
        ],
    )


def _entity_type(value: str) -> str:
    lower = value.lower()
    if re.search(r"\blaw\s*(?:[1-9]|10)\b", lower):
        return "law"
    if any(token in lower for token in ("equation", "=", "∑", "∫", "α")):
        return "equation"
    if re.search(
        r"\b(?:genesis|exodus|psalm|john|romans|galatians|corinthians)\b", lower
    ):
        return "scripture"
    if any(
        token in lower
        for token in (
            "force",
            "quantum",
            "entropy",
            "relativity",
            "gravity",
            "coherence",
        )
    ):
        return "physics_concept"
    if any(
        token in lower
        for token in ("theorem", "proof", "topology", "symmetry", "manifold")
    ):
        return "math_concept"
    if any(
        token in lower
        for token in ("grace", "sin", "christ", "redemption", "faith", "logos")
    ):
        return "spiritual_term"
    return "general"


@coco.fn
async def build_graph(
    docs: list[ExtractedDoc],
    entity_table: neo4j.TableTarget[Entity],
    relationship_rel: neo4j.RelationTarget[GraphEdge],
    mention_rel: neo4j.RelationTarget[Any],
    derives_rel: neo4j.RelationTarget[GraphEdge],
    isomorphic_rel: neo4j.RelationTarget[GraphEdge],
    cites_rel: neo4j.RelationTarget[CitationEdge],
) -> None:
    entities: set[str] = set()
    mentions: set[tuple[str, str]] = set()
    title_to_filename = {doc.title.casefold(): doc.filename for doc in docs}
    basename_to_filename = {
        pathlib.PurePath(doc.filename).name.casefold(): doc.filename for doc in docs
    }

    for doc in docs:
        for concept in doc.concepts:
            if concept.strip():
                entities.add(concept.strip())
                mentions.add((doc.filename, concept.strip()))
        for triple in doc.triples:
            if not triple.subject or not triple.object:
                continue
            entities.update((triple.subject, triple.object))
            mentions.update(
                ((doc.filename, triple.subject), (doc.filename, triple.object))
            )
            edge = GraphEdge(
                id=await generate_id((triple.subject, triple.predicate, triple.object)),
                predicate=triple.predicate,
                confidence=triple.confidence,
            )
            target = (
                derives_rel
                if triple.predicate == "derives_from"
                else isomorphic_rel
                if triple.predicate in {"is_isomorphic_to", "isomorphic_to"}
                else relationship_rel
            )
            target.declare_relation(
                from_id=triple.subject, to_id=triple.object, record=edge
            )
        for citation in doc.citations:
            target_filename = title_to_filename.get(
                citation.casefold()
            ) or basename_to_filename.get(citation.casefold())
            if target_filename and target_filename != doc.filename:
                cites_rel.declare_relation(
                    from_id=doc.filename,
                    to_id=target_filename,
                    record=CitationEdge(
                        id=await generate_id((doc.filename, target_filename)),
                        cited_title=citation,
                    ),
                )

    for value in sorted(entities):
        entity_table.declare_record(
            row=Entity(value=value, entity_type=_entity_type(value))
        )
    for filename, value in sorted(mentions):
        mention_rel.declare_relation(from_id=filename, to_id=value)


@coco.fn
async def app_main(sourcedir: pathlib.Path) -> None:
    document_table = await neo4j.mount_table_target(
        KG_DB,
        "Document",
        await neo4j.TableSchema.from_class(Document, primary_key="filename"),
        primary_key="filename",
    )
    entity_table = await neo4j.mount_table_target(
        KG_DB,
        "Entity",
        await neo4j.TableSchema.from_class(Entity, primary_key="value"),
        primary_key="value",
    )
    law_table = await neo4j.mount_table_target(
        KG_DB,
        "Law",
        await neo4j.TableSchema.from_class(Law, primary_key="number"),
        primary_key="number",
    )
    spiritual_term_table = await neo4j.mount_table_target(
        KG_DB,
        "SpiritualTerm",
        await neo4j.TableSchema.from_class(SpiritualTerm, primary_key="term"),
        primary_key="term",
    )
    await neo4j.mount_table_target(
        KG_DB,
        "Axiom",
        await neo4j.TableSchema.from_class(Axiom, primary_key="id"),
        primary_key="id",
    )
    await coco.mount(
        coco.component_subpath("seed_nodes"),
        declare_seed_nodes,
        law_table,
        spiritual_term_table,
    )
    relationship_schema = await neo4j.TableSchema.from_class(
        GraphEdge, primary_key="id"
    )
    relationship_rel = await neo4j.mount_relation_target(
        KG_DB,
        "RELATIONSHIP",
        entity_table,
        entity_table,
        relationship_schema,
        primary_key="id",
    )
    derives_rel = await neo4j.mount_relation_target(
        KG_DB,
        "DERIVES_FROM",
        entity_table,
        entity_table,
        relationship_schema,
        primary_key="id",
    )
    isomorphic_rel = await neo4j.mount_relation_target(
        KG_DB,
        "ISOMORPHIC_TO",
        entity_table,
        entity_table,
        relationship_schema,
        primary_key="id",
    )
    mention_rel = await neo4j.mount_relation_target(
        KG_DB, "MENTION", document_table, entity_table
    )
    cites_rel = await neo4j.mount_relation_target(
        KG_DB,
        "CITES",
        document_table,
        document_table,
        await neo4j.TableSchema.from_class(CitationEdge, primary_key="id"),
        primary_key="id",
    )

    files = localfs.walk_dir(
        sourcedir,
        recursive=True,
        path_matcher=PatternFilePathMatcher(
            included_patterns=[
                "**/*.md",
                "**/*.markdown",
                "**/*.html",
                "**/*.txt",
                "**/*.docx",
                "**/*.pdf",
            ]
        ),
    )
    jobs = []
    async for path_key, file in files.items():
        jobs.append(
            coco.use_mount(
                coco.component_subpath("file", path_key),
                process_file,
                file,
                path_key,
                document_table,
            )
        )
    docs: list[ExtractedDoc] = list(await asyncio.gather(*jobs))
    await coco.mount(
        coco.component_subpath("build_graph"),
        build_graph,
        docs,
        entity_table,
        relationship_rel,
        mention_rel,
        derives_rel,
        isomorphic_rel,
        cites_rel,
    )


app = coco.App(
    coco.AppConfig(name="TheophysicsKnowledgeGraph"),
    app_main,
    sourcedir=pathlib.Path(os.environ.get("SOURCE_DIR", "./sample_docs")),
)
