from dataclasses import dataclass
from pathlib import Path
from statistics import median
from typing import Literal

import pymupdf


def normalize_spaces(text: str) -> str:
    return text.replace("\u00a0", " ").replace("\u202f", " ").replace("\u2007", " ")


@dataclass
class Chunk:
    text: str
    page_start: int
    page_end: int
    section: str | None = None


class ChunkingService:
    def __init__(self, size: int = 1000, overlap: int = 150):
        if size <= 0 or not 0 <= overlap < size:
            raise ValueError("Require size > 0 and 0 <= overlap < size")
        self.size = size
        self.overlap = overlap

    def chunk_pdf(
        self, path: str | Path, method: Literal["size", "structure"] = "structure"
    ) -> list[Chunk]:
        with pymupdf.open(path) as document:
            if method == "size":
                pages = [(i + 1, page.get_text(sort=True)) for i, page in enumerate(document)]
                return self._size_chunks(pages)
            if method == "structure":
                return self._structure_chunks(document)
            raise ValueError("Method must be 'size' or 'structure'")

    def _size_chunks(
        self, pages: list[tuple[int, str]], section: str | None = None
    ) -> list[Chunk]:
        text = ""
        spans = []
        for number, content in pages:
            content = normalize_spaces(content).strip()
            if not content:
                continue
            if text:
                text += "\n"
            start = len(text)
            text += content
            spans.append((start, len(text), number))

        chunks = []
        start = 0
        while start < len(text):
            end = min(start + self.size, len(text))
            if end < len(text):
                # Prefer a word boundary while keeping forward progress.
                boundary = text.rfind(" ", start + max(self.overlap + 1, self.size // 2), end)
                if boundary > start:
                    end = boundary
            part = text[start:end].strip()
            touched = [page for a, b, page in spans if a < end and b > start]
            if part and touched:
                chunks.append(Chunk(part, touched[0], touched[-1], section))
            if end == len(text):
                break
            start = max(start + 1, end - self.overlap)
        return chunks

    def _structure_chunks(self, document) -> list[Chunk]:
        blocks = []
        sizes = []
        for index, page in enumerate(document):
            for block in page.get_text("dict", sort=True)["blocks"]:
                if "lines" not in block:
                    continue
                spans = [span for line in block["lines"] for span in line["spans"]]
                text = normalize_spaces("\n".join(
                    "".join(span["text"] for span in line["spans"])
                    for line in block["lines"]
                )).strip()
                if not text or not spans:
                    continue
                font_size = max(span["size"] for span in spans)
                blocks.append((index + 1, text, font_size))
                sizes.extend(span["size"] for span in spans for _ in range(min(len(span["text"]), 100)))
        # Typical text size provides a heuristic for detecting headings.
        body_size = median(sizes) if sizes else 0
        chunks = []
        section = None
        pending = []
        for page, text, font_size in blocks:
            is_heading = font_size >= body_size * 1.2 and len(text) <= 180
            if is_heading:
                chunks.extend(self._size_chunks(pending, section))
                pending = []
                section = text.replace("\n", " ")
            pending.append((page, text))
        chunks.extend(self._size_chunks(pending, section))
        return chunks
