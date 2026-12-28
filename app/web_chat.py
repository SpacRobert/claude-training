from http.server import ThreadingHTTPServer

from app.controllers.http_controller import Handler
from app.vector_store import VectorStore


def main() -> None:
    store = VectorStore()
    store.initialize()
    store.clear_documents()
    print("Documentele și chunkurile din PostgreSQL au fost golite la pornire.", flush=True)
    print("Deschide http://127.0.0.1:8000 în browser.")
    with ThreadingHTTPServer(("127.0.0.1", 8000), Handler) as server:
        server.serve_forever()


if __name__ == "__main__":
    main()
