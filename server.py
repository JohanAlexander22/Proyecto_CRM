"""ClientHub HTTP server & REST API backed by Microsoft SQL Server."""

from __future__ import annotations

import json
import mimetypes
import os
import re
import secrets
import time
from datetime import datetime
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from urllib.parse import parse_qs, unquote, urlparse

import pyodbc

from db.database import (
    BASE_DIR,
    get_connection,
    hash_password,
    init_db,
    new_id,
    serialize_client,
    serialize_inter,
    serialize_user,
    verify_password,
)

VALID_ESTADOS = ("Prospecto", "Activo", "En seguimiento", "Inactivo")
VALID_TIPOS_CLIENTE = ("Persona", "Empresa")
VALID_TIPOS_INTER = ("Llamada", "Reunión", "Correo", "Nota")
VALID_PERFILES = ("Administrador", "Estándar")
VALID_USER_ESTADOS = ("Activo", "Inactivo")
VALID_COLORS = ("dorado", "rojo", "azul", "morado", "verde")
EMAIL_RE = re.compile(r"^\S+@\S+\.\S+$")

BLOCKED_PREFIXES = ("db/", "tests/", "__pycache__/")
BLOCKED_EXTENSIONS = (".py", ".pyc", ".db", ".sqlite", ".sql")


def now_ms() -> int:
    return int(time.time() * 1000)


def today_iso() -> str:
    return datetime.now().strftime("%Y-%m-%d")


class ClientHubHandler(BaseHTTPRequestHandler):
    """Handles static frontend assets and /api/* REST endpoints."""

    server_version = "ClientHub/1.0"
    db_name: str | None = None

    def log_message(self, format: str, *args) -> None:
        if os.environ.get("CLIENTHUB_QUIET") == "1":
            return
        super().log_message(format, *args)

    # ------------------------------------------------------------------
    # Request / response helpers
    # ------------------------------------------------------------------
    def _send_json(self, status: int, payload: dict) -> None:
        body = json.dumps(payload, ensure_ascii=False).encode("utf-8")
        self.send_response(status)
        self.send_header("Content-Type", "application/json; charset=utf-8")
        self.send_header("Content-Length", str(len(body)))
        self.send_header("Cache-Control", "no-store")
        self.end_headers()
        self.wfile.write(body)

    def _read_json(self) -> dict | None:
        length = int(self.headers.get("Content-Length", "0") or 0)
        if length <= 0:
            return {}
        raw = self.rfile.read(length)
        try:
            data = json.loads(raw.decode("utf-8"))
            return data if isinstance(data, dict) else None
        except (UnicodeDecodeError, json.JSONDecodeError):
            return None

    def _get_token(self) -> str | None:
        auth = self.headers.get("Authorization", "")
        if auth.startswith("Bearer "):
            return auth[7:].strip() or None
        return None

    def _get_current_user(self, conn: pyodbc.Connection) -> pyodbc.Row | None:
        token = self._get_token()
        if not token:
            return None
        row = conn.execute(
            """
            SELECT u.*
            FROM dbo.sessions s
            JOIN dbo.users u ON u.id = s.uid
            WHERE s.token = ? AND s.exp > ? AND u.estado = N'Activo'
            """,
            (token, now_ms()),
        ).fetchone()
        return row

    def _require_auth(self, conn: pyodbc.Connection) -> pyodbc.Row | None:
        user = self._get_current_user(conn)
        if not user:
            self._send_json(401, {"error": "Sesión no válida o expirada"})
            return None
        return user

    def _require_admin(self, conn: pyodbc.Connection) -> pyodbc.Row | None:
        user = self._require_auth(conn)
        if not user:
            return None
        if user.perfil != "Administrador":
            self._send_json(403, {"error": "Se requieren permisos de administrador"})
            return None
        return user

    # ------------------------------------------------------------------
    # HTTP method dispatchers
    # ------------------------------------------------------------------
    def do_GET(self) -> None:
        parsed = urlparse(self.path)
        path = unquote(parsed.path)
        if path.startswith("/api/"):
            self._handle_api_get(path, parse_qs(parsed.query))
        else:
            self._serve_static(path)

    def do_POST(self) -> None:
        parsed = urlparse(self.path)
        path = unquote(parsed.path)
        if not path.startswith("/api/"):
            self._send_json(404, {"error": "Ruta no encontrada"})
            return
        self._handle_api_post(path)

    def do_PUT(self) -> None:
        parsed = urlparse(self.path)
        path = unquote(parsed.path)
        if not path.startswith("/api/"):
            self._send_json(404, {"error": "Ruta no encontrada"})
            return
        self._handle_api_put(path)

    def do_PATCH(self) -> None:
        parsed = urlparse(self.path)
        path = unquote(parsed.path)
        if not path.startswith("/api/"):
            self._send_json(404, {"error": "Ruta no encontrada"})
            return
        self._handle_api_patch(path)

    def do_DELETE(self) -> None:
        parsed = urlparse(self.path)
        path = unquote(parsed.path)
        if not path.startswith("/api/"):
            self._send_json(404, {"error": "Ruta no encontrada"})
            return
        self._handle_api_delete(path)

    # ------------------------------------------------------------------
    # Static file serving
    # ------------------------------------------------------------------
    def _serve_static(self, req_path: str) -> None:
        rel = req_path.lstrip("/") or "index.html"
        rel_norm = rel.replace("\\", "/")
        if (
            ".." in rel_norm.split("/")
            or rel_norm.startswith(BLOCKED_PREFIXES)
            or rel_norm.endswith(BLOCKED_EXTENSIONS)
        ):
            self.send_error(403, "Forbidden")
            return

        target = (BASE_DIR / rel_norm).resolve()
        if not str(target).startswith(str(BASE_DIR.resolve())) or not target.is_file():
            self.send_error(404, "Not Found")
            return

        ctype, _ = mimetypes.guess_type(str(target))
        if ctype is None:
            ctype = "application/octet-stream"
        if ctype.startswith("text/") or ctype in ("application/javascript", "application/json"):
            ctype = f"{ctype}; charset=utf-8"

        data = target.read_bytes()
        self.send_response(200)
        self.send_header("Content-Type", ctype)
        self.send_header("Content-Length", str(len(data)))
        self.end_headers()
        self.wfile.write(data)

    # ------------------------------------------------------------------
    # API GET
    # ------------------------------------------------------------------
    def _handle_api_get(self, path: str, query: dict[str, list[str]]) -> None:
        conn = get_connection(self.db_name)
        try:
            if path == "/api/health":
                self._send_json(200, {"ok": True})
                return

            if path == "/api/auth/me":
                user = self._require_auth(conn)
                if not user:
                    return
                self._send_json(200, {"user": serialize_user(user)})
                return

            if path == "/api/bootstrap":
                user = self._require_auth(conn)
                if not user:
                    return
                users = [serialize_user(r) for r in conn.execute("SELECT * FROM dbo.users ORDER BY nombre").fetchall()]
                clients = [serialize_client(r) for r in conn.execute("SELECT * FROM dbo.clients ORDER BY nombre").fetchall()]
                inter = [serialize_inter(r) for r in conn.execute("SELECT * FROM dbo.inter ORDER BY fecha DESC").fetchall()]
                self._send_json(200, {"users": users, "clients": clients, "inter": inter})
                return

            if path == "/api/users":
                user = self._require_auth(conn)
                if not user:
                    return
                users = [serialize_user(r) for r in conn.execute("SELECT * FROM dbo.users ORDER BY nombre").fetchall()]
                self._send_json(200, {"users": users})
                return

            if path == "/api/clients":
                user = self._require_auth(conn)
                if not user:
                    return
                q = (query.get("q", [""])[0]).strip().lower()
                estado = (query.get("estado", [""])[0]).strip()
                sql = "SELECT * FROM dbo.clients WHERE 1=1"
                params: list[str] = []
                if estado:
                    sql += " AND estado = ?"
                    params.append(estado)
                if q:
                    like = f"%{q}%"
                    sql += " AND (LOWER(nombre) LIKE ? OR LOWER(tel) LIKE ? OR LOWER(correo) LIKE ?)"
                    params.extend([like, like, like])
                sql += " ORDER BY nombre"
                rows = conn.execute(sql, params).fetchall()
                self._send_json(200, {"clients": [serialize_client(r) for r in rows]})
                return

            if path.startswith("/api/clients/"):
                user = self._require_auth(conn)
                if not user:
                    return
                cid = path[len("/api/clients/"):].strip("/")
                row = conn.execute("SELECT * FROM dbo.clients WHERE id = ?", (cid,)).fetchone()
                if not row:
                    self._send_json(404, {"error": "Cliente no encontrado"})
                    return
                inters = conn.execute(
                    "SELECT * FROM dbo.inter WHERE cid = ? ORDER BY fecha DESC", (cid,)
                ).fetchall()
                self._send_json(
                    200,
                    {
                        "client": serialize_client(row),
                        "inter": [serialize_inter(r) for r in inters],
                    },
                )
                return

            if path == "/api/interactions":
                user = self._require_auth(conn)
                if not user:
                    return
                cid = (query.get("cid", [""])[0]).strip()
                desde = (query.get("desde", [""])[0]).strip()
                hasta = (query.get("hasta", [""])[0]).strip()
                sql = "SELECT * FROM dbo.inter WHERE 1=1"
                params = []
                if cid:
                    sql += " AND cid = ?"
                    params.append(cid)
                if desde:
                    sql += " AND LEFT(fecha, 10) >= ?"
                    params.append(desde)
                if hasta:
                    sql += " AND LEFT(fecha, 10) <= ?"
                    params.append(hasta)
                sql += " ORDER BY fecha DESC"
                rows = conn.execute(sql, params).fetchall()
                self._send_json(200, {"inter": [serialize_inter(r) for r in rows]})
                return

            if path == "/api/reports":
                user = self._require_auth(conn)
                if not user:
                    return
                desde = (query.get("desde", [""])[0]).strip() or "0000-01-01"
                hasta = (query.get("hasta", [""])[0]).strip() or "9999-12-31"
                clients = [serialize_client(r) for r in conn.execute("SELECT * FROM dbo.clients").fetchall()]
                inters = [
                    serialize_inter(r)
                    for r in conn.execute(
                        "SELECT * FROM dbo.inter WHERE LEFT(fecha, 10) >= ? AND LEFT(fecha, 10) <= ?",
                        (desde, hasta),
                    ).fetchall()
                ]
                self._send_json(
                    200,
                    {
                        "clients_by_status": {e: sum(1 for c in clients if c["estado"] == e) for e in VALID_ESTADOS},
                        "new_clients_count": sum(1 for c in clients if desde <= c["fecha"] <= hasta),
                        "interactions_by_type": {t: sum(1 for i in inters if i["tipo"] == t) for t in VALID_TIPOS_INTER},
                    },
                )
                return

            self._send_json(404, {"error": "Endpoint no encontrado"})
        finally:
            conn.close()

    # ------------------------------------------------------------------
    # API POST
    # ------------------------------------------------------------------
    def _handle_api_post(self, path: str) -> None:
        data = self._read_json()
        if data is None:
            self._send_json(400, {"error": "JSON inválido"})
            return

        conn = get_connection(self.db_name)
        try:
            if path == "/api/auth/login":
                email = str(data.get("email", "")).strip().lower()
                password = str(data.get("pass", ""))
                user = conn.execute(
                    "SELECT * FROM dbo.users WHERE LOWER(email) = ?", (email,)
                ).fetchone()
                if not user or not verify_password(password, user.pass_hash):
                    self._send_json(401, {"error": "Usuario o contraseña incorrectos"})
                    return
                if user.estado != "Activo":
                    self._send_json(403, {"error": "Cuenta desactivada"})
                    return
                token = secrets.token_urlsafe(32)
                exp = now_ms() + 7 * 24 * 60 * 60 * 1000
                conn.execute(
                    "INSERT INTO dbo.sessions (token, uid, exp) VALUES (?, ?, ?)",
                    (token, user.id, exp),
                )
                conn.commit()
                self._send_json(200, {"token": token, "user": serialize_user(user)})
                return

            if path == "/api/auth/register":
                nombre = str(data.get("nombre", "")).strip()
                email = str(data.get("email", "")).strip().lower()
                password = str(data.get("pass", ""))
                if not nombre or not email:
                    self._send_json(400, {"error": "Nombre y correo son obligatorios"})
                    return
                if not EMAIL_RE.match(email):
                    self._send_json(400, {"error": "Escribe un correo válido"})
                    return
                if len(password) < 6:
                    self._send_json(400, {"error": "La contraseña debe tener al menos 6 caracteres"})
                    return
                if conn.execute("SELECT 1 FROM dbo.users WHERE LOWER(email) = ?", (email,)).fetchone():
                    self._send_json(409, {"error": "Ese correo ya está registrado"})
                    return
                uid = new_id("u")
                conn.execute(
                    """
                    INSERT INTO dbo.users (id, nombre, email, perfil, estado, pass_hash, color, created_at)
                    VALUES (?, ?, ?, N'Estándar', N'Activo', ?, N'dorado', ?)
                    """,
                    (uid, nombre, email, hash_password(password), today_iso()),
                )
                token = secrets.token_urlsafe(32)
                exp = now_ms() + 7 * 24 * 60 * 60 * 1000
                conn.execute(
                    "INSERT INTO dbo.sessions (token, uid, exp) VALUES (?, ?, ?)",
                    (token, uid, exp),
                )
                conn.commit()
                user = conn.execute("SELECT * FROM dbo.users WHERE id = ?", (uid,)).fetchone()
                self._send_json(201, {"token": token, "user": serialize_user(user)})
                return

            if path == "/api/auth/logout":
                token = self._get_token()
                if token:
                    conn.execute("DELETE FROM dbo.sessions WHERE token = ?", (token,))
                    conn.commit()
                self._send_json(200, {"ok": True})
                return

            if path == "/api/auth/forgot":
                email = str(data.get("email", "")).strip().lower()
                if not EMAIL_RE.match(email):
                    self._send_json(400, {"error": "Escribe un correo válido"})
                    return
                user = conn.execute(
                    "SELECT * FROM dbo.users WHERE LOWER(email) = ? AND estado = N'Activo'",
                    (email,),
                ).fetchone()
                demo_code = None
                if user:
                    demo_code = str(100000 + secrets.randbelow(900000))
                    conn.execute("DELETE FROM dbo.resets WHERE LOWER(email) = ?", (email,))
                    conn.execute(
                        "INSERT INTO dbo.resets (email, code, exp) VALUES (?, ?, ?)",
                        (email, demo_code, now_ms() + 15 * 60 * 1000),
                    )
                    conn.commit()
                resp = {"ok": True}
                if demo_code is not None:
                    resp["demoCode"] = demo_code
                self._send_json(200, resp)
                return

            if path == "/api/auth/reset":
                email = str(data.get("email", "")).strip().lower()
                code = str(data.get("code", "")).strip()
                password = str(data.get("pass", ""))
                reset_row = conn.execute(
                    "SELECT * FROM dbo.resets WHERE LOWER(email) = ? AND code = ? AND exp > ?",
                    (email, code, now_ms()),
                ).fetchone()
                if not reset_row:
                    self._send_json(400, {"error": "El código no es válido o venció. Solicita uno nuevo."})
                    return
                if len(password) < 6:
                    self._send_json(400, {"error": "La contraseña debe tener al menos 6 caracteres"})
                    return
                conn.execute(
                    "UPDATE dbo.users SET pass_hash = ? WHERE LOWER(email) = ?",
                    (hash_password(password), email),
                )
                conn.execute("DELETE FROM dbo.resets WHERE id = ?", (reset_row.id,))
                conn.commit()
                self._send_json(200, {"ok": True})
                return

            if path == "/api/users":
                admin = self._require_admin(conn)
                if not admin:
                    return
                nombre = str(data.get("nombre", "")).strip()
                email = str(data.get("email", "")).strip().lower()
                perfil = str(data.get("perfil", "Estándar"))
                estado = str(data.get("estado", "Activo"))
                password = str(data.get("pass", ""))
                if not nombre or not email:
                    self._send_json(400, {"error": "Nombre y usuario o correo son obligatorios"})
                    return
                if perfil not in VALID_PERFILES or estado not in VALID_USER_ESTADOS:
                    self._send_json(400, {"error": "Perfil o estado no válido"})
                    return
                if len(password) < 6:
                    self._send_json(400, {"error": "La contraseña debe tener al menos 6 caracteres"})
                    return
                if conn.execute("SELECT 1 FROM dbo.users WHERE LOWER(email) = ?", (email,)).fetchone():
                    self._send_json(409, {"error": "Ese usuario ya existe"})
                    return
                uid = new_id("u")
                conn.execute(
                    """
                    INSERT INTO dbo.users (id, nombre, email, perfil, estado, pass_hash, color, created_at)
                    VALUES (?, ?, ?, ?, ?, ?, N'dorado', ?)
                    """,
                    (uid, nombre, email, perfil, estado, hash_password(password), today_iso()),
                )
                conn.commit()
                user = conn.execute("SELECT * FROM dbo.users WHERE id = ?", (uid,)).fetchone()
                self._send_json(201, {"user": serialize_user(user)})
                return

            if path == "/api/clients":
                user = self._require_auth(conn)
                if not user:
                    return
                err, cleaned = self._validate_client_payload(conn, data, existing_id=None, fallback_resp=user.id)
                if err:
                    self._send_json(400, {"error": err})
                    return
                cid = new_id("c")
                fecha = today_iso()
                conn.execute(
                    """
                    INSERT INTO dbo.clients (id, nombre, tipo, tel, correo, dir, doc, estado, resp, obs, fecha, prox)
                    VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, N'')
                    """,
                    (
                        cid,
                        cleaned["nombre"],
                        cleaned["tipo"],
                        cleaned["tel"],
                        cleaned["correo"],
                        cleaned["dir"],
                        cleaned["doc"],
                        cleaned["estado"],
                        cleaned["resp"],
                        cleaned["obs"],
                        fecha,
                    ),
                )
                conn.commit()
                row = conn.execute("SELECT * FROM dbo.clients WHERE id = ?", (cid,)).fetchone()
                self._send_json(201, {"client": serialize_client(row)})
                return

            if path == "/api/interactions":
                user = self._require_auth(conn)
                if not user:
                    return
                cid = str(data.get("cid", "")).strip()
                tipo = str(data.get("tipo", "")).strip()
                fecha = str(data.get("fecha", "")).strip()
                desc = str(data.get("desc", "")).strip()
                res = str(data.get("res", "")).strip()
                prox = str(data.get("prox", "")).strip()
                nuevo_estado = str(data.get("estado", "")).strip()

                client = conn.execute("SELECT * FROM dbo.clients WHERE id = ?", (cid,)).fetchone()
                if not client:
                    self._send_json(404, {"error": "Cliente no encontrado"})
                    return
                if tipo not in VALID_TIPOS_INTER:
                    self._send_json(400, {"error": "Tipo de interacción no válido"})
                    return
                if not desc or not fecha:
                    self._send_json(400, {"error": "Completa la descripción y la fecha"})
                    return
                if nuevo_estado and nuevo_estado not in VALID_ESTADOS:
                    self._send_json(400, {"error": "Estado no válido"})
                    return

                iid = new_id("i")
                conn.execute(
                    """
                    INSERT INTO dbo.inter (id, cid, tipo, fecha, [desc], res, uid)
                    VALUES (?, ?, ?, ?, ?, ?, ?)
                    """,
                    (iid, cid, tipo, fecha, desc, res, user.id),
                )
                if prox:
                    conn.execute("UPDATE dbo.clients SET prox = ? WHERE id = ?", (prox, cid))
                if nuevo_estado:
                    conn.execute("UPDATE dbo.clients SET estado = ? WHERE id = ?", (nuevo_estado, cid))
                conn.commit()

                inter_row = conn.execute("SELECT * FROM dbo.inter WHERE id = ?", (iid,)).fetchone()
                client_row = conn.execute("SELECT * FROM dbo.clients WHERE id = ?", (cid,)).fetchone()
                self._send_json(
                    201,
                    {
                        "interaction": serialize_inter(inter_row),
                        "client": serialize_client(client_row),
                    },
                )
                return

            self._send_json(404, {"error": "Endpoint no encontrado"})
        finally:
            conn.close()

    # ------------------------------------------------------------------
    # API PUT
    # ------------------------------------------------------------------
    def _handle_api_put(self, path: str) -> None:
        data = self._read_json()
        if data is None:
            self._send_json(400, {"error": "JSON inválido"})
            return

        conn = get_connection(self.db_name)
        try:
            if path.startswith("/api/clients/"):
                user = self._require_auth(conn)
                if not user:
                    return
                cid = path[len("/api/clients/"):].strip("/")
                existing = conn.execute("SELECT * FROM dbo.clients WHERE id = ?", (cid,)).fetchone()
                if not existing:
                    self._send_json(404, {"error": "Cliente no encontrado"})
                    return
                err, cleaned = self._validate_client_payload(
                    conn, data, existing_id=cid, fallback_resp=existing.resp
                )
                if err:
                    self._send_json(400, {"error": err})
                    return
                conn.execute(
                    """
                    UPDATE dbo.clients
                    SET nombre = ?, tipo = ?, tel = ?, correo = ?, dir = ?, doc = ?, estado = ?, resp = ?, obs = ?
                    WHERE id = ?
                    """,
                    (
                        cleaned["nombre"],
                        cleaned["tipo"],
                        cleaned["tel"],
                        cleaned["correo"],
                        cleaned["dir"],
                        cleaned["doc"],
                        cleaned["estado"],
                        cleaned["resp"],
                        cleaned["obs"],
                        cid,
                    ),
                )
                conn.commit()
                updated = conn.execute("SELECT * FROM dbo.clients WHERE id = ?", (cid,)).fetchone()
                self._send_json(200, {"client": serialize_client(updated)})
                return

            if path.startswith("/api/users/"):
                user = self._require_auth(conn)
                if not user:
                    return
                uid = path[len("/api/users/"):].strip("/")
                target = conn.execute("SELECT * FROM dbo.users WHERE id = ?", (uid,)).fetchone()
                if not target:
                    self._send_json(404, {"error": "Usuario no encontrado"})
                    return

                is_admin = user.perfil == "Administrador"
                is_self = user.id == uid
                if not is_admin and not is_self:
                    self._send_json(403, {"error": "No tienes permisos para editar este usuario"})
                    return

                nombre = str(data.get("nombre", target.nombre)).strip()
                email = str(data.get("email", target.email)).strip().lower()
                color = str(data.get("color", target.color)).strip()
                if not nombre or not email:
                    self._send_json(400, {"error": "El nombre y el correo son obligatorios"})
                    return
                if color not in VALID_COLORS:
                    color = target.color
                if conn.execute(
                    "SELECT 1 FROM dbo.users WHERE LOWER(email) = ? AND id != ?", (email, uid)
                ).fetchone():
                    self._send_json(409, {"error": "Ese correo ya está en uso"})
                    return

                perfil = target.perfil
                estado = target.estado
                pass_hash = target.pass_hash

                if is_admin:
                    if "perfil" in data:
                        if data["perfil"] not in VALID_PERFILES:
                            self._send_json(400, {"error": "Perfil no válido"})
                            return
                        perfil = data["perfil"]
                    if "estado" in data:
                        if data["estado"] not in VALID_USER_ESTADOS:
                            self._send_json(400, {"error": "Estado no válido"})
                            return
                        estado = data["estado"]
                    if data.get("pass"):
                        pw = str(data["pass"])
                        if len(pw) < 6:
                            self._send_json(400, {"error": "La contraseña debe tener al menos 6 caracteres"})
                            return
                        pass_hash = hash_password(pw)

                conn.execute(
                    """
                    UPDATE dbo.users
                    SET nombre = ?, email = ?, perfil = ?, estado = ?, pass_hash = ?, color = ?
                    WHERE id = ?
                    """,
                    (nombre, email, perfil, estado, pass_hash, color, uid),
                )
                conn.commit()
                updated = conn.execute("SELECT * FROM dbo.users WHERE id = ?", (uid,)).fetchone()
                self._send_json(200, {"user": serialize_user(updated)})
                return

            self._send_json(404, {"error": "Endpoint no encontrado"})
        finally:
            conn.close()

    # ------------------------------------------------------------------
    # API PATCH
    # ------------------------------------------------------------------
    def _handle_api_patch(self, path: str) -> None:
        data = self._read_json()
        if data is None:
            self._send_json(400, {"error": "JSON inválido"})
            return

        conn = get_connection(self.db_name)
        try:
            if path.startswith("/api/clients/") and path.endswith("/estado"):
                user = self._require_auth(conn)
                if not user:
                    return
                cid = path[len("/api/clients/") : -len("/estado")].strip("/")
                estado = str(data.get("estado", "")).strip()
                if estado not in VALID_ESTADOS:
                    self._send_json(400, {"error": "Estado no válido"})
                    return
                if not conn.execute("SELECT 1 FROM dbo.clients WHERE id = ?", (cid,)).fetchone():
                    self._send_json(404, {"error": "Cliente no encontrado"})
                    return
                conn.execute("UPDATE dbo.clients SET estado = ? WHERE id = ?", (estado, cid))
                conn.commit()
                updated = conn.execute("SELECT * FROM dbo.clients WHERE id = ?", (cid,)).fetchone()
                self._send_json(200, {"client": serialize_client(updated)})
                return

            if path.startswith("/api/users/") and path.endswith("/toggle"):
                admin = self._require_admin(conn)
                if not admin:
                    return
                uid = path[len("/api/users/") : -len("/toggle")].strip("/")
                if uid == admin.id:
                    self._send_json(400, {"error": "No puedes desactivar tu propia cuenta"})
                    return
                target = conn.execute("SELECT * FROM dbo.users WHERE id = ?", (uid,)).fetchone()
                if not target:
                    self._send_json(404, {"error": "Usuario no encontrado"})
                    return
                new_estado = "Inactivo" if target.estado == "Activo" else "Activo"
                conn.execute("UPDATE dbo.users SET estado = ? WHERE id = ?", (new_estado, uid))
                if new_estado == "Inactivo":
                    conn.execute("DELETE FROM dbo.sessions WHERE uid = ?", (uid,))
                conn.commit()
                updated = conn.execute("SELECT * FROM dbo.users WHERE id = ?", (uid,)).fetchone()
                self._send_json(200, {"user": serialize_user(updated)})
                return

            if path.startswith("/api/users/") and path.endswith("/password"):
                admin = self._require_admin(conn)
                if not admin:
                    return
                uid = path[len("/api/users/") : -len("/password")].strip("/")
                password = str(data.get("pass", ""))
                if len(password) < 6:
                    self._send_json(400, {"error": "Mínimo 6 caracteres"})
                    return
                if not conn.execute("SELECT 1 FROM dbo.users WHERE id = ?", (uid,)).fetchone():
                    self._send_json(404, {"error": "Usuario no encontrado"})
                    return
                conn.execute(
                    "UPDATE dbo.users SET pass_hash = ? WHERE id = ?",
                    (hash_password(password), uid),
                )
                conn.commit()
                self._send_json(200, {"ok": True})
                return

            self._send_json(404, {"error": "Endpoint no encontrado"})
        finally:
            conn.close()

    # ------------------------------------------------------------------
    # API DELETE
    # ------------------------------------------------------------------
    def _handle_api_delete(self, path: str) -> None:
        conn = get_connection(self.db_name)
        try:
            if path.startswith("/api/clients/"):
                admin = self._require_admin(conn)
                if not admin:
                    return
                cid = path[len("/api/clients/"):].strip("/")
                existing = conn.execute("SELECT 1 FROM dbo.clients WHERE id = ?", (cid,)).fetchone()
                if not existing:
                    self._send_json(404, {"error": "Cliente no encontrado"})
                    return
                conn.execute("DELETE FROM dbo.clients WHERE id = ?", (cid,))
                conn.commit()
                self._send_json(200, {"ok": True})
                return

            self._send_json(404, {"error": "Endpoint no encontrado"})
        finally:
            conn.close()

    # ------------------------------------------------------------------
    # Validation helpers
    # ------------------------------------------------------------------
    def _validate_client_payload(
        self,
        conn: pyodbc.Connection,
        data: dict,
        existing_id: str | None,
        fallback_resp: str,
    ) -> tuple[str | None, dict]:
        nombre = str(data.get("nombre", "")).strip()
        tipo = str(data.get("tipo", "Persona")).strip()
        tel = str(data.get("tel", "")).strip()
        correo = str(data.get("correo", "")).strip()
        dir_val = str(data.get("dir", "")).strip()
        doc = str(data.get("doc", "")).strip()
        estado = str(data.get("estado", "Prospecto")).strip()
        resp = str(data.get("resp", fallback_resp)).strip() or fallback_resp
        obs = str(data.get("obs", "")).strip()

        if not nombre:
            return "El nombre es obligatorio", {}
        if tipo not in VALID_TIPOS_CLIENTE:
            return "Tipo de cliente no válido", {}
        if not tel or len(re.sub(r"\D", "", tel)) < 7:
            return "Escribe un teléfono válido", {}
        if correo and not EMAIL_RE.match(correo):
            return "Correo no válido", {}
        if estado not in VALID_ESTADOS:
            return "Estado no válido", {}
        if not conn.execute("SELECT 1 FROM dbo.users WHERE id = ?", (resp,)).fetchone():
            return "Responsable no válido", {}
        if doc:
            dup_sql = "SELECT 1 FROM dbo.clients WHERE doc = ?" + (" AND id != ?" if existing_id else "")
            dup_params = (doc, existing_id) if existing_id else (doc,)
            if conn.execute(dup_sql, dup_params).fetchone():
                return "La cédula o RNC ya está registrada", {}

        return None, {
            "nombre": nombre,
            "tipo": tipo,
            "tel": tel,
            "correo": correo,
            "dir": dir_val,
            "doc": doc,
            "estado": estado,
            "resp": resp,
            "obs": obs,
        }


def run_server(host: str = "127.0.0.1", port: int = 8000, db_name: str | None = None) -> None:
    init_db(db_name)
    ClientHubHandler.db_name = db_name
    httpd = ThreadingHTTPServer((host, port), ClientHubHandler)
    print(f"ClientHub server running at http://{host}:{port}")
    try:
        httpd.serve_forever()
    except KeyboardInterrupt:
        pass
    finally:
        httpd.server_close()


if __name__ == "__main__":
    port = int(os.environ.get("PORT", "8000"))
    run_server(port=port)
