"""SQL Server database connection, schema initialization, and password hashing utilities."""

from __future__ import annotations

import hashlib
import hmac
import os
import re
import secrets
from datetime import datetime
from pathlib import Path

import pyodbc

BASE_DIR = Path(__file__).resolve().parent.parent
DB_DIR = Path(__file__).resolve().parent
SCHEMA_PATH = DB_DIR / "schema.sql"

DEFAULT_SERVER = r".\HUMBERTO"
DEFAULT_DATABASE = "ClientHub"
DEFAULT_DRIVER = "ODBC Driver 18 for SQL Server"


def hash_password(password: str, salt: str | None = None) -> str:
    """Hash a password using PBKDF2-HMAC-SHA256 with a random salt."""
    if salt is None:
        salt = secrets.token_hex(16)
    digest = hashlib.pbkdf2_hmac(
        "sha256",
        password.encode("utf-8"),
        salt.encode("utf-8"),
        120_000,
    ).hex()
    return f"{salt}${digest}"


def verify_password(password: str, stored_hash: str) -> bool:
    """Verify a plaintext password against a stored salt$hash value."""
    try:
        salt, expected_digest = stored_hash.split("$", 1)
    except ValueError:
        return False
    actual = hash_password(password, salt)
    return hmac.compare_digest(actual, f"{salt}${expected_digest}")


def new_id(prefix: str) -> str:
    """Generate a compact unique ID with a given prefix."""
    return f"{prefix}{secrets.token_hex(6)}"


def _validate_db_name(name: str) -> str:
    if not re.fullmatch(r"[A-Za-z0-9_]+", name):
        raise ValueError(f"Nombre de base de datos no válido: {name}")
    return name


def build_connection_string(database: str | None = None) -> str:
    """Build an ODBC connection string for SQL Server."""
    driver = os.environ.get("CLIENTHUB_SQL_DRIVER", DEFAULT_DRIVER)
    server = os.environ.get("CLIENTHUB_SQL_SERVER", DEFAULT_SERVER)
    db_name = database or os.environ.get("CLIENTHUB_SQL_DATABASE", DEFAULT_DATABASE)
    user = os.environ.get("CLIENTHUB_SQL_USER", "").strip()
    password = os.environ.get("CLIENTHUB_SQL_PASSWORD", "").strip()

    parts = [
        f"DRIVER={{{driver}}}",
        f"SERVER={server}",
        f"DATABASE={db_name}",
        "TrustServerCertificate=yes",
    ]
    if user:
        parts.append(f"UID={user}")
        parts.append(f"PWD={password}")
    else:
        parts.append("Trusted_Connection=yes")
    return ";".join(parts) + ";"


def get_connection(db_name: str | None = None, autocommit: bool = False) -> pyodbc.Connection:
    """Open a pyodbc connection to SQL Server."""
    conn_str = build_connection_string(database=db_name)
    return pyodbc.connect(conn_str, autocommit=autocommit)


def init_db(db_name: str | None = None) -> None:
    """Create the SQL Server database if needed, apply schema.sql, and seed initial admin."""
    target_db = _validate_db_name(db_name or os.environ.get("CLIENTHUB_SQL_DATABASE", DEFAULT_DATABASE))

    master_conn = get_connection(db_name="master", autocommit=True)
    try:
        exists = master_conn.execute("SELECT DB_ID(?)", (target_db,)).fetchone()[0]
        if exists is None:
            master_conn.execute(f"CREATE DATABASE [{target_db}]")
    finally:
        master_conn.close()

    schema_sql = SCHEMA_PATH.read_text(encoding="utf-8")
    conn = get_connection(db_name=target_db)
    try:
        conn.execute(schema_sql)
        existing = conn.execute("SELECT COUNT(*) FROM dbo.users").fetchone()[0]
        if existing == 0:
            now_iso = datetime.now().strftime("%Y-%m-%d")
            conn.execute(
                """
                INSERT INTO dbo.users (id, nombre, email, perfil, estado, pass_hash, color, created_at)
                VALUES (?, ?, ?, ?, ?, ?, ?, ?)
                """,
                (
                    "u1",
                    "Administrador",
                    "admin@clienthub.com",
                    "Administrador",
                    "Activo",
                    hash_password("admin123"),
                    "dorado",
                    now_iso,
                ),
            )
        conn.commit()
    finally:
        conn.close()


def serialize_user(row: pyodbc.Row) -> dict:
    """Convert a user DB row to a safe public dict (never exposing pass_hash)."""
    return {
        "id": row.id,
        "nombre": row.nombre,
        "email": row.email,
        "perfil": row.perfil,
        "estado": row.estado,
        "color": row.color,
    }


def serialize_client(row: pyodbc.Row) -> dict:
    """Convert a client DB row to a dict matching frontend expectations."""
    return {
        "id": row.id,
        "nombre": row.nombre,
        "tipo": row.tipo,
        "tel": row.tel,
        "correo": row.correo,
        "dir": row.dir,
        "doc": row.doc,
        "estado": row.estado,
        "resp": row.resp,
        "obs": row.obs,
        "fecha": row.fecha,
        "prox": row.prox,
    }


def serialize_inter(row: pyodbc.Row) -> dict:
    """Convert an interaction DB row to a dict matching frontend expectations."""
    return {
        "id": row.id,
        "cid": row.cid,
        "tipo": row.tipo,
        "fecha": row.fecha,
        "desc": row.desc,
        "res": row.res,
        "uid": row.uid,
    }
