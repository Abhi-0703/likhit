"""Turn Document AI's blocks and values into Likhit's clauses and fields."""

import re

from engine.models import Clause, Field

HEADINGS = {"headline", "section-title"}


def _plain(text: str) -> str:
    """Tables arrive as HTML; turn them into readable lines."""
    text = re.sub(r"</td>\s*<td>", ": ", text)
    text = re.sub(r"</tr>", "; ", text)
    return " ".join(re.sub(r"<[^>]+>", " ", text).split())


def clauses_from_parse(parsed: dict) -> list[Clause]:
    """Each paragraph or table becomes a clause, filed under the heading above it."""
    clauses, heading = [], ""
    for document in parsed["documents"]:
        for page in document["pages"]:
            for block in sorted(page["blocks"], key=lambda b: b.get("reading_order", 0)):
                if block.get("layout_tag") in HEADINGS:
                    heading = _plain(block["text"])
                elif text := _plain(block.get("text", "")):
                    clauses.append(
                        Clause(id=block["block_id"], page=page["page_num"], heading=heading, text=text,
                               box=block.get("bbox_norm") or [])
                    )
    return clauses


def is_complete(parsed: dict) -> bool:
    """Only a fully read document lets us say a promise is not in it."""
    return parsed.get("status") == "completed" and not parsed.get("usage", {}).get("pages_failed")


def fields_from_extract(extracted: dict) -> list[Field]:
    notes = extracted.get("annotations") or {}
    fields = []
    for name, value in (extracted.get("result") or {}).items():
        note = notes.get(name) or {}
        source = (note.get("sources") or [{}])[0]
        fields.append(
            Field(name=name, value=value, confidence=note.get("confidence") or 0.0,
                  page=source.get("page_num"), box=source.get("bbox_norm") or [])
        )
    return fields
