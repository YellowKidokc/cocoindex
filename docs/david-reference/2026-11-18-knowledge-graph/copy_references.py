"""Preserve David's supplied graph screenshots/transcript; no indexing or API calls."""

from datetime import datetime, timezone
import hashlib
import html
import json
from pathlib import Path

DEST = Path(__file__).resolve().parent
SCREENSHOTS = Path(r"C:\Users\David\Documents\ShareX\Screenshots\2026-11")
SOURCES = [
    (
        SCREENSHOTS / "chrome_fC1pXIaWuk.png",
        "images/chrome_fC1pXIaWuk.png",
        "Concentric rings: applications, routines, memory and skills",
    ),
    (
        SCREENSHOTS / "chrome_G60GahZloH.png",
        "images/chrome_G60GahZloH.png",
        "Cluster/force layout of the same collection",
    ),
    (
        SCREENSHOTS / "explorer_Xof57ir29g.png",
        "images/explorer_Xof57ir29g.png",
        "Expanded rings with visible file neighborhoods",
    ),
    (
        SCREENSHOTS / "explorer_JHBac4SdLM.png",
        "images/explorer_JHBac4SdLM.png",
        "Selected branch isolated while the rest of the graph dims",
    ),
    (
        Path(
            r"C:\Users\David\.codex\attachments\a14ddcb7-0466-4602-b2a9-db5788205d85\Pasted text.txt"
        ),
        "second-brain-video-transcript.txt",
        "User-supplied video transcript, not executable brain.js source",
    ),
]


def main():
    records = []
    for source, relative, description in SOURCES:
        data = source.read_bytes()
        digest = hashlib.sha256(data).hexdigest()
        target = DEST / relative
        target.parent.mkdir(parents=True, exist_ok=True)
        if target.exists() and target.read_bytes() != data:
            raise RuntimeError(f"Different content already exists: {target}")
        if not target.exists():
            target.write_bytes(data)
        assert hashlib.sha256(target.read_bytes()).hexdigest() == digest
        records.append(
            {
                "source": str(source),
                "copy": relative,
                "bytes": len(data),
                "sha256": digest,
                "description": description,
            }
        )
    manifest = {
        "created_at": datetime.now(timezone.utc).isoformat(),
        "operation": "copy_only_hash_verified",
        "sources_preserved": True,
        "records": records,
        "scope": "Reference intake only. No graph build, indexing, repository research or API calls.",
    }
    (DEST / "COPY_RECEIPT.json").write_text(
        json.dumps(manifest, indent=2), encoding="utf8"
    )
    cards = []
    for record in records:
        if record["copy"].endswith(".png"):
            src, label = (
                html.escape(record["copy"], quote=True),
                html.escape(record["description"]),
            )
            cards.append(
                f'<figure><a href="{src}"><img src="{src}" alt="{label}" loading="lazy"></a><figcaption>{label}</figcaption></figure>'
            )
    page = """<!doctype html><html lang="en"><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><title>David's knowledge-graph references</title><style>body{font:16px/1.6 system-ui;background:#10151d;color:#e4ebf4;max-width:1300px;margin:auto;padding:26px}a{color:#e5c76b}main{display:grid;grid-template-columns:repeat(auto-fit,minmax(300px,1fr));gap:22px}figure{margin:0;padding:12px;border:1px solid #465064;border-radius:9px}img{width:100%;height:auto}figcaption{padding:10px 0}</style><h1>Knowledge-graph design references</h1><p>Saved November 18, 2026 · original screenshots and transcript preserved.</p><p><a href="README.md">Read the handoff</a> · <a href="second-brain-video-transcript.txt">Video transcript</a> · <a href="COPY_RECEIPT.json">Verified copy receipt</a></p><main>"""
    (DEST / "index.html").write_text(
        page + "".join(cards) + "</main></html>", encoding="utf8"
    )
    print(f"Preserved {len(records)} files with matching SHA-256: {DEST}")


if __name__ == "__main__":
    main()
