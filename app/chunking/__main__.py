import argparse
import json
from dataclasses import asdict
from pathlib import Path

from app.chunking import ChunkingService


def main():
    parser = argparse.ArgumentParser(description="Split PDF text into RAG chunks.")
    default_pdf = Path(__file__).resolve().parents[2] / "test" / "ecuatii_si_inecuatii_matematica.pdf"
    parser.add_argument("pdf", type=Path, nargs="?", default=default_pdf,
                        help="PDF path (defaults to the project PDF)")
    parser.add_argument("--method", choices=["size", "structure"], default="structure")
    parser.add_argument("--size", type=int, default=1000, help="Maximum characters per chunk")
    parser.add_argument("--overlap", type=int, default=150, help="Overlapping characters")
    parser.add_argument("--output", type=Path, help="Override the default JSON output path")
    args = parser.parse_args()

    chunks = ChunkingService(args.size, args.overlap).chunk_pdf(args.pdf, args.method)

    result = json.dumps([asdict(chunk) for chunk in chunks], ensure_ascii=False, indent=2)
    output = args.output or Path(__file__).resolve().parent / "result" / f"chunks-{args.method}.json"
    output.parent.mkdir(parents=True, exist_ok=True)
    output.write_text(result, encoding="utf-8")
    print(f"Saved {len(chunks)} chunks to {output}")


if __name__ == "__main__":
    main()
