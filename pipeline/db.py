import os

import psycopg
from dotenv import load_dotenv

# Lê o arquivo .env e coloca DATABASE_URL nas variáveis de ambiente
load_dotenv()


def conectar():
    """Abre e devolve uma conexão com o banco do Neon."""
    url = os.environ["DATABASE_URL"]
    return psycopg.connect(url)


# Só roda quando o arquivo é executado direto (python -m pipeline.db)
if __name__ == "__main__":
    with conectar() as conn:
        resultado = conn.execute("SELECT version()").fetchone()
        print("Conectado!", resultado[0])