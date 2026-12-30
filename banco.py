import psycopg
from psycopg import sql
from psycopg.rows import dict_row

import config

MAX_TENTATIVAS = 3
MINUTOS_BLOQUEIO = 5

def _conectar(banco=config.DB_NAME, **opcoes):
    return psycopg.connect(
        host=config.DB_HOST,
        port=config.DB_PORT,
        user=config.DB_USER,
        password=config.DB_PASSWORD,
        dbname=banco,
        **opcoes,
    )

# noinspection SqlNoDataSourceInspection
def inicializar():
    with _conectar("postgres", autocommit=True) as conn:
        existe = conn.execute(
            "SELECT 1 FROM pg_database WHERE datname = %s", (config.DB_NAME,)
        ).fetchone()
        if not existe:
            conn.execute(
                sql.SQL("CREATE DATABASE {}").format(sql.Identifier(config.DB_NAME))
            )

    with _conectar() as conn:
        conn.execute(
            """
            CREATE TABLE IF NOT EXISTS usuarios (
                id            INTEGER GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
                nome          VARCHAR(100) NOT NULL,
                email         VARCHAR(150) NOT NULL UNIQUE,
                senha_hash    TEXT NOT NULL,
                criado_em     TIMESTAMPTZ NOT NULL DEFAULT now(),
                atualizado_em TIMESTAMPTZ NOT NULL DEFAULT now()
            )
            """
        )
        conn.execute(
            """
            ALTER TABLE usuarios
              ADD COLUMN IF NOT EXISTS tentativas_falhas INTEGER NOT NULL DEFAULT 0,
              ADD COLUMN IF NOT EXISTS bloqueado_ate TIMESTAMPTZ
            """
        )

# noinspection SqlNoDataSourceInspection
def inserir_usuario(nome, email, senha_hash):
    with _conectar() as conn:
        conn.execute(
            "INSERT INTO usuarios (nome, email, senha_hash) VALUES (%s, %s, %s)",
            (nome, email, senha_hash),
        )

# noinspection SqlNoDataSourceInspection
def buscar_por_email(email):
    with _conectar(row_factory=dict_row) as conn:
        return conn.execute(
            "SELECT * FROM usuarios WHERE email = %s", (email,)
        ).fetchone()

# noinspection SqlNoDataSourceInspection
def atualizar_usuario(usuario_id, nome, email, senha_hash):
    with _conectar() as conn:
        conn.execute(
            """
            UPDATE usuarios
               SET nome = %s, email = %s, senha_hash = %s, atualizado_em = now()
             WHERE id = %s
            """,
            (nome, email, senha_hash, usuario_id),
        )

# noinspection SqlNoDataSourceInspection
def excluir_usuario(usuario_id):
    with _conectar() as conn:
        conn.execute("DELETE FROM usuarios WHERE id = %s", (usuario_id,))

def registrar_falha_login(usuario_id):
    with _conectar(row_factory=dict_row) as conn:
        return conn.execute(
            """
            UPDATE usuarios
               SET tentativas_falhas = tentativas_falhas + 1,
                   bloqueado_ate = CASE
                       WHEN tentativas_falhas + 1 >= %s
                       THEN now() + make_interval(mins => %s)
                       ELSE bloqueado_ate
                   END
             WHERE id = %s
         RETURNING tentativas_falhas, bloqueado_ate
            """,
            (MAX_TENTATIVAS, MINUTOS_BLOQUEIO, usuario_id),
        ).fetchone()


def resetar_tentativas(usuario_id):
    with _conectar() as conn:
        conn.execute(
            "UPDATE usuarios SET tentativas_falhas = 0, bloqueado_ate = NULL WHERE id = %s",
            (usuario_id,),
        )