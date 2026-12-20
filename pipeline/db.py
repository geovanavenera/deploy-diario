import os

import psycopg
from dotenv import load_dotenv

# Lê o arquivo .env e coloca DATABASE_URL nas variáveis de ambiente
load_dotenv()


def conectar():
    """Abre e devolve uma conexão com o banco do Neon.

    No computador, DATABASE_URL vem do .env; no GitHub Actions, de um secret.
    A URL nunca é impressa: ela contém a senha.
    """
    url = os.getenv("DATABASE_URL")
    if not url:  # pega variável ausente e também vazia (secret criado sem valor)
        raise RuntimeError(
            "DATABASE_URL não está definida. No computador: crie o .env na raiz. "
            "No GitHub Actions: crie o secret DATABASE_URL e passe no env do passo."
        )
    return psycopg.connect(url)


# Só roda quando o arquivo é executado direto (python -m pipeline.db)
if __name__ == "__main__":
    with conectar() as conn:
        resultado = conn.execute("SELECT version()").fetchone()
        print("Conectado!", resultado[0])