from http.server import ThreadingHTTPServer

from app.controllers.http_controller import Handler


def main() -> None:
    print("Deschide http://127.0.0.1:8000 în browser.")
    with ThreadingHTTPServer(("127.0.0.1", 8000), Handler) as server:
        server.serve_forever()


if __name__ == "__main__":
    main()
