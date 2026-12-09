"""Automated integration tests for ClientHub backend, SQL Server database, and API."""

from __future__ import annotations

import json
import os
import secrets
import sys
import threading
import unittest
from http.server import ThreadingHTTPServer
from pathlib import Path
from urllib.error import HTTPError
from urllib.request import Request, urlopen

ROOT_DIR = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT_DIR))

from db.database import get_connection, init_db  # noqa: E402
from server import ClientHubHandler  # noqa: E402


class ClientHubAPITest(unittest.TestCase):
    @classmethod
    def setUpClass(cls) -> None:
        os.environ["CLIENTHUB_QUIET"] = "1"
        cls.test_db = f"ClientHub_Test_{secrets.token_hex(4)}"
        init_db(cls.test_db)

        ClientHubHandler.db_name = cls.test_db
        cls.httpd = ThreadingHTTPServer(("127.0.0.1", 0), ClientHubHandler)
        cls.port = cls.httpd.server_address[1]
        cls.base_url = f"http://127.0.0.1:{cls.port}"
        cls.thread = threading.Thread(target=cls.httpd.serve_forever, daemon=True)
        cls.thread.start()

    @classmethod
    def tearDownClass(cls) -> None:
        cls.httpd.shutdown()
        cls.httpd.server_close()
        master = get_connection(db_name="master", autocommit=True)
        try:
            master.execute(
                f"IF DB_ID(?) IS NOT NULL BEGIN "
                f"ALTER DATABASE [{cls.test_db}] SET SINGLE_USER WITH ROLLBACK IMMEDIATE; "
                f"DROP DATABASE [{cls.test_db}]; END",
                (cls.test_db,),
            )
        finally:
            master.close()

    def request(
        self,
        method: str,
        path: str,
        body: dict | None = None,
        token: str | None = None,
    ) -> tuple[int, dict | str]:
        url = f"{self.base_url}{path}"
        headers = {}
        data = None
        if body is not None:
            data = json.dumps(body).encode("utf-8")
            headers["Content-Type"] = "application/json"
        if token:
            headers["Authorization"] = f"Bearer {token}"
        req = Request(url, data=data, headers=headers, method=method)
        try:
            with urlopen(req) as resp:
                raw = resp.read().decode("utf-8")
                ctype = resp.headers.get("Content-Type", "")
                if "application/json" in ctype:
                    return resp.status, json.loads(raw)
                return resp.status, raw
        except HTTPError as exc:
            raw = exc.read().decode("utf-8")
            try:
                return exc.code, json.loads(raw)
            except json.JSONDecodeError:
                return exc.code, raw

    def test_01_static_and_security(self) -> None:
        status, html = self.request("GET", "/")
        self.assertEqual(status, 200)
        self.assertIn("<title>ClientHub</title>", html)

        status_py, _ = self.request("GET", "/server.py")
        self.assertEqual(status_py, 403)

        status_db, _ = self.request("GET", "/db/schema.sql")
        self.assertEqual(status_db, 403)

    def test_02_auth_register_login_and_reset(self) -> None:
        # Public user registration
        st, reg = self.request(
            "POST",
            "/api/auth/register",
            {"nombre": "Ana Pérez", "email": "ana@empresa.com", "pass": "clave123"},
        )
        self.assertEqual(st, 201)
        self.assertIn("token", reg)
        self.assertEqual(reg["user"]["perfil"], "Estándar")
        ana_token = reg["token"]

        # Duplicate registration rejected
        st_dup, _ = self.request(
            "POST",
            "/api/auth/register",
            {"nombre": "Otra Ana", "email": "ana@empresa.com", "pass": "clave123"},
        )
        self.assertEqual(st_dup, 409)

        # Password stored as PBKDF2 hash, not plaintext
        conn = get_connection(db_name=self.test_db)
        row = conn.execute("SELECT pass_hash FROM dbo.users WHERE email = ?", ("ana@empresa.com",)).fetchone()
        conn.close()
        self.assertIsNotNone(row)
        self.assertIn("$", row.pass_hash)
        self.assertNotEqual(row.pass_hash, "clave123")

        # Session check
        st_me, me_data = self.request("GET", "/api/auth/me", token=ana_token)
        self.assertEqual(st_me, 200)
        self.assertEqual(me_data["user"]["email"], "ana@empresa.com")

        # Forgot & reset password
        st_f, f_data = self.request("POST", "/api/auth/forgot", {"email": "ana@empresa.com"})
        self.assertEqual(st_f, 200)
        code = f_data["demoCode"]

        st_r, _ = self.request(
            "POST",
            "/api/auth/reset",
            {"email": "ana@empresa.com", "code": code, "pass": "nueva456"},
        )
        self.assertEqual(st_r, 200)

        # Login with new password
        st_l, l_data = self.request(
            "POST",
            "/api/auth/login",
            {"email": "ana@empresa.com", "pass": "nueva456"},
        )
        self.assertEqual(st_l, 200)
        self.assertIn("token", l_data)

        # Logout invalidates token
        st_out, _ = self.request("POST", "/api/auth/logout", token=l_data["token"])
        self.assertEqual(st_out, 200)
        st_me2, _ = self.request("GET", "/api/auth/me", token=l_data["token"])
        self.assertEqual(st_me2, 401)

    def test_03_clients_crud_queries_and_interactions(self) -> None:
        # Login as admin and standard user
        _, adm = self.request(
            "POST",
            "/api/auth/login",
            {"email": "admin@clienthub.com", "pass": "admin123"},
        )
        admin_token = adm["token"]

        _, std = self.request(
            "POST",
            "/api/auth/login",
            {"email": "ana@empresa.com", "pass": "nueva456"},
        )
        std_token = std["token"]

        # Create client
        st_c, c_data = self.request(
            "POST",
            "/api/clients",
            {
                "nombre": "Comercial Caribe SRL",
                "tipo": "Empresa",
                "tel": "809-555-0199",
                "correo": "contacto@caribe.do",
                "dir": "Av. Winston Churchill 10",
                "doc": "130-12345-1",
                "estado": "Prospecto",
                "resp": adm["user"]["id"],
                "obs": "Cliente potencial",
            },
            token=std_token,
        )
        self.assertEqual(st_c, 201)
        cid = c_data["client"]["id"]

        # Duplicate RNC rejected
        st_dup, _ = self.request(
            "POST",
            "/api/clients",
            {
                "nombre": "Otro",
                "tipo": "Persona",
                "tel": "809-555-0000",
                "doc": "130-12345-1",
                "estado": "Prospecto",
            },
            token=std_token,
        )
        self.assertEqual(st_dup, 400)

        # Query clients
        st_q, q_data = self.request("GET", "/api/clients?q=caribe&estado=Prospecto", token=std_token)
        self.assertEqual(st_q, 200)
        self.assertEqual(len(q_data["clients"]), 1)
        self.assertEqual(q_data["clients"][0]["id"], cid)

        # Update client
        st_u, u_data = self.request(
            "PUT",
            f"/api/clients/{cid}",
            {
                "nombre": "Comercial Caribe SRL",
                "tipo": "Empresa",
                "tel": "809-555-0199",
                "correo": "ventas@caribe.do",
                "dir": "Av. Winston Churchill 10",
                "doc": "130-12345-1",
                "estado": "Activo",
                "resp": adm["user"]["id"],
                "obs": "Actualizado",
            },
            token=std_token,
        )
        self.assertEqual(st_u, 200)
        self.assertEqual(u_data["client"]["correo"], "ventas@caribe.do")

        # Patch status
        st_p, p_data = self.request(
            "PATCH",
            f"/api/clients/{cid}/estado",
            {"estado": "En seguimiento"},
            token=std_token,
        )
        self.assertEqual(st_p, 200)
        self.assertEqual(p_data["client"]["estado"], "En seguimiento")

        # Register follow-up interaction
        st_i, i_data = self.request(
            "POST",
            "/api/interactions",
            {
                "cid": cid,
                "tipo": "Llamada",
                "fecha": "2026-12-07T15:30",
                "desc": "Cotización enviada por correo",
                "res": "Interesado",
                "prox": "2026-12-15",
                "estado": "Activo",
            },
            token=std_token,
        )
        self.assertEqual(st_i, 201)
        self.assertEqual(i_data["client"]["prox"], "2026-12-15")
        self.assertEqual(i_data["client"]["estado"], "Activo")

        # Query client detail + interactions
        st_det, det_data = self.request("GET", f"/api/clients/{cid}", token=std_token)
        self.assertEqual(st_det, 200)
        self.assertEqual(len(det_data["inter"]), 1)

        # Standard user cannot delete client
        st_del_std, _ = self.request("DELETE", f"/api/clients/{cid}", token=std_token)
        self.assertEqual(st_del_std, 403)

        # Admin can delete client and interactions cascade
        st_del_adm, _ = self.request("DELETE", f"/api/clients/{cid}", token=admin_token)
        self.assertEqual(st_del_adm, 200)

        st_det2, _ = self.request("GET", f"/api/clients/{cid}", token=admin_token)
        self.assertEqual(st_det2, 404)

    def test_04_admin_users_and_profile(self) -> None:
        _, adm = self.request(
            "POST",
            "/api/auth/login",
            {"email": "admin@clienthub.com", "pass": "admin123"},
        )
        admin_token = adm["token"]

        # Admin creates a user
        st_u, u_data = self.request(
            "POST",
            "/api/users",
            {
                "nombre": "Carlos Gómez",
                "email": "carlos@empresa.com",
                "perfil": "Estándar",
                "estado": "Activo",
                "pass": "secret123",
            },
            token=admin_token,
        )
        self.assertEqual(st_u, 201)
        uid = u_data["user"]["id"]

        # Toggle user to Inactivo
        st_t, t_data = self.request("PATCH", f"/api/users/{uid}/toggle", {}, token=admin_token)
        self.assertEqual(st_t, 200)
        self.assertEqual(t_data["user"]["estado"], "Inactivo")

        # Inactive user cannot log in
        st_inact, _ = self.request(
            "POST",
            "/api/auth/login",
            {"email": "carlos@empresa.com", "pass": "secret123"},
        )
        self.assertEqual(st_inact, 403)

        # Profile color update
        st_col, col_data = self.request(
            "PUT",
            f"/api/users/{adm['user']['id']}",
            {"color": "azul"},
            token=admin_token,
        )
        self.assertEqual(st_col, 200)
        self.assertEqual(col_data["user"]["color"], "azul")


if __name__ == "__main__":
    unittest.main(verbosity=2)
