from .service import VectorStore

if __name__ == "__main__":
    VectorStore().initialize()
    print("PostgreSQL schema and pgvector are ready.")
