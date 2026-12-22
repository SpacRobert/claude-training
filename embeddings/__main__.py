import argparse
import json
from pathlib import Path
from urllib.error import URLError

from embeddings import EmbeddingService


def main():
    root = Path(__file__).resolve().parent.parent
    parser = argparse.ArgumentParser(description="Embed PDF chunks using Ollama.")
    parser.add_argument("--input", type=Path, default=root / "chunking/result/chunks-structure.json")
    parser.add_argument("--output", type=Path, default=root / "embeddings/result/embeddings.json")
    parser.add_argument("--model")
    parser.add_argument("--batch-size", type=int, default=16)
    args = parser.parse_args()
    if not args.input.exists():
        parser.error(f"Missing input: {args.input}. Run python -m chunking --method size first.")
    chunks = json.loads(args.input.read_text(encoding="utf-8"))
    try:
        service = EmbeddingService(model=args.model)
        results = service.embed_chunks(chunks, args.batch_size)
    except (URLError, ValueError, KeyError) as exc:
        parser.exit(1, f"Embedding failed: {exc}\n")
    args.output.parent.mkdir(parents=True, exist_ok=True)
    args.output.write_text(json.dumps({
        "model": service.model,
        "dimension": len(results[0]["embedding"]) if results else 0,
        "chunks": results,
    }, ensure_ascii=False, indent=2), encoding="utf-8")
    print(f"Saved {len(results)} embeddings to {args.output}")


if __name__ == "__main__":
    main()
