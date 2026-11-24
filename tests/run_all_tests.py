import json
import os
import sys
import tempfile
import threading
import time
import unittest
import urllib.error
import urllib.request

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)

os.environ["VERBUM_ENV"] = "test"
os.environ["VERBUM_QUIET_LOGS"] = "1"
os.environ["VERBUM_SESSION_SECRET"] = "test-secret-key-for-automated-suite-2026"

from backend.db import VerbumDB
from backend.security import (
    create_signed_token,
    hash_password,
    validate_day_key,
    validate_email,
    validate_name,
    validate_password,
    verify_password,
    verify_signed_token,
)
from backend.server import create_server


def http_req(base_url, method, path, body=None, token=None, raw_body=None):
    headers = {}
    data = None
    if raw_body is not None:
        data = raw_body
        headers["Content-Type"] = "application/json"
    elif body is not None:
        data = json.dumps(body).encode("utf-8")
        headers["Content-Type"] = "application/json"
    if token:
        headers["Authorization"] = f"Bearer {token}"
    req = urllib.request.Request(base_url + path, data=data, headers=headers, method=method)
    try:
        with urllib.request.urlopen(req, timeout=8) as r:
            raw = r.read()
            ctype = r.headers.get("Content-Type", "")
            parsed = json.loads(raw.decode("utf-8")) if "application/json" in ctype else raw.decode("utf-8", errors="replace")
            return r.status, dict(r.headers), parsed
    except urllib.error.HTTPError as e:
        raw = e.read()
        try:
            parsed = json.loads(raw.decode("utf-8"))
        except Exception:
            parsed = raw.decode("utf-8", errors="replace")
        return e.code, dict(e.headers), parsed


class VerbumUnitTests(unittest.TestCase):
    def test_password_scrypt_and_salt_uniqueness(self):
        h1, s1 = hash_password("Fidelidade2026")
        h2, s2 = hash_password("Fidelidade2026")
        self.assertNotEqual(s1, s2)
        self.assertNotEqual(h1, h2)
        self.assertTrue(verify_password("Fidelidade2026", h1, s1))
        self.assertFalse(verify_password("SenhaErrada1", h1, s1))

    def test_signed_token_integrity_and_tamper_rejection(self):
        token, _ = create_signed_token(42, ttl_seconds=60)
        payload = verify_signed_token(token)
        self.assertIsNotNone(payload)
        self.assertEqual(payload["uid"], 42)
        tampered = token[:-4] + "AAAA"
        self.assertIsNone(verify_signed_token(tampered))

    def test_validators(self):
        self.assertEqual(validate_email("  Beto@Exemplo.COM "), "beto@exemplo.com")
        self.assertIsNone(validate_email("invalido-sem-arroba"))
        self.assertTrue(validate_password("Verbum2026")[0])
        self.assertFalse(validate_password("12345")[0])
        self.assertFalse(validate_password("apenasletras")[0])
        self.assertEqual(validate_name("  Maria   José "), "Maria José")
        self.assertIsNone(validate_name("A"))
        self.assertTrue(validate_day_key("2026-11-23"))
        self.assertFalse(validate_day_key("23/11/2026"))


class VerbumIntegrationSecurityPerfTests(unittest.TestCase):
    def setUp(self):
        self.tmpdir = tempfile.TemporaryDirectory()
        self.db_path = os.path.join(self.tmpdir.name, "test_verbum.db")
        self.server = create_server(host="127.0.0.1", port=0, db_path=self.db_path, static_dir=os.path.join(ROOT, "frontend"))
        self.port = self.server.server_address[1]
        self.base = f"http://127.0.0.1:{self.port}"
        self.thread = threading.Thread(target=self.server.serve_forever, daemon=True)
        self.thread.start()

    def tearDown(self):
        self.server.shutdown()
        self.server.server_close()
        self.tmpdir.cleanup()

    def test_01_first_access_pwa_and_legal_routes(self):
        st, hdrs, html = http_req(self.base, "GET", "/")
        self.assertEqual(st, 200)
        self.assertIn("VERBUM", html)
        self.assertEqual(hdrs.get("X-Content-Type-Options"), "nosniff")
        self.assertEqual(hdrs.get("X-Frame-Options"), "DENY")

        for route in ["/manifest.webmanifest", "/sw.js", "/privacy.html", "/terms.html"]:
            s, _, _ = http_req(self.base, "GET", route)
            self.assertEqual(s, 200, f"Falha na rota {route}")

        st_h, hdrs_h, body_h = http_req(self.base, "GET", "/api/health")
        self.assertEqual(st_h, 200)
        self.assertEqual(body_h["status"], "ok")
        self.assertEqual(hdrs_h.get("Cache-Control"), "no-store")

    def test_02_full_auth_lifecycle_persistence_and_restart(self):
        # Register
        st, _, reg = http_req(self.base, "POST", "/api/auth/register", {
            "name": "Beto Paes",
            "email": "beto.teste@verbum.app",
            "password": "Verbum2026"
        })
        self.assertEqual(st, 201)
        token = reg["token"]

        # Duplicate registration rejected
        st_dup, _, _ = http_req(self.base, "POST", "/api/auth/register", {
            "name": "Outro",
            "email": "beto.teste@verbum.app",
            "password": "Verbum2026"
        })
        self.assertEqual(st_dup, 409)

        # Persist Lectio highlights, notes, commitments and preferences
        st_put, _, _ = http_req(self.base, "PUT", "/api/sync/day", {
            "dayKey": "2026-11-23",
            "highlights": ["v2", "v4"],
            "notes": {"meditatio": "Entregar com confiança.", "oratio": "Senhor, confio em Vós."},
            "commitments": {"0": True}
        }, token=token)
        self.assertEqual(st_put, 200)

        st_pref, _, _ = http_req(self.base, "PUT", "/api/preferences", {"fontSize": "lg", "vesperMode": True}, token=token)
        self.assertEqual(st_pref, 200)

        # Simulate full server restart on the same SQLite database
        self.server.shutdown()
        self.server.server_close()
        self.server = create_server(host="127.0.0.1", port=0, db_path=self.db_path, static_dir=os.path.join(ROOT, "frontend"))
        self.port = self.server.server_address[1]
        self.base = f"http://127.0.0.1:{self.port}"
        self.thread = threading.Thread(target=self.server.serve_forever, daemon=True)
        self.thread.start()

        # Verify persisted data survives restart
        st_sync, _, sync_data = http_req(self.base, "GET", "/api/sync", token=token)
        self.assertEqual(st_sync, 200)
        self.assertEqual(sync_data["highlightedVerses"]["2026-11-23"], ["v2", "v4"])
        self.assertEqual(sync_data["notes"]["2026-11-23"]["meditatio"], "Entregar com confiança.")
        self.assertEqual(sync_data["preferences"]["fontSize"], "lg")
        self.assertTrue(sync_data["preferences"]["vesperMode"])

        # LGPD Export
        st_exp, _, exp_data = http_req(self.base, "GET", "/api/user/export", token=token)
        self.assertEqual(st_exp, 200)
        self.assertEqual(exp_data["account"]["email"], "beto.teste@verbum.app")

        # Online SQLite Backup verification
        backup_file = os.path.join(self.tmpdir.name, "backup.db")
        self.server.db.backup_to(backup_file)
        self.assertTrue(os.path.isfile(backup_file) and os.path.getsize(backup_file) > 0)

        # Logout revokes token
        st_out, _, _ = http_req(self.base, "POST", "/api/auth/logout", {}, token=token)
        self.assertEqual(st_out, 200)
        st_after, _, _ = http_req(self.base, "GET", "/api/auth/me", token=token)
        self.assertEqual(st_after, 401)

    def test_03_password_recovery_and_account_deletion(self):
        st, _, _ = http_req(self.base, "POST", "/api/auth/register", {
            "name": "Clara Assis",
            "email": "clara@verbum.app",
            "password": "Password123"
        })
        self.assertEqual(st, 201)

        # Request reset code
        st_f, _, forgot = http_req(self.base, "POST", "/api/auth/forgot-password", {"email": "clara@verbum.app"})
        self.assertEqual(st_f, 200)
        code = forgot.get("testResetCode")
        self.assertEqual(len(code), 6)

        # Reset password
        st_r, _, _ = http_req(self.base, "POST", "/api/auth/reset-password", {
            "email": "clara@verbum.app",
            "code": code,
            "newPassword": "NovaSenha2026"
        })
        self.assertEqual(st_r, 200)

        # Old password must fail, new password must succeed
        st_old, _, _ = http_req(self.base, "POST", "/api/auth/login", {"email": "clara@verbum.app", "password": "Password123"})
        self.assertEqual(st_old, 401)
        st_new, _, login_res = http_req(self.base, "POST", "/api/auth/login", {"email": "clara@verbum.app", "password": "NovaSenha2026"})
        self.assertEqual(st_new, 200)
        token = login_res["token"]

        # Delete account: wrong password -> 403, right password -> 200
        st_bad_del, _, _ = http_req(self.base, "DELETE", "/api/auth/account", {"password": "Errada123"}, token=token)
        self.assertEqual(st_bad_del, 403)
        st_del, _, _ = http_req(self.base, "DELETE", "/api/auth/account", {"password": "NovaSenha2026"}, token=token)
        self.assertEqual(st_del, 200)

        # Deleted account can no longer authenticate
        st_gone, _, _ = http_req(self.base, "GET", "/api/auth/me", token=token)
        self.assertEqual(st_gone, 401)

    def test_04_invalid_data_security_and_rate_limiting(self):
        # Malformed JSON
        st_mal, _, _ = http_req(self.base, "POST", "/api/auth/login", raw_body=b"{invalid-json")
        self.assertEqual(st_mal, 400)

        # Unauthorized access to protected routes
        st_unauth, _, _ = http_req(self.base, "GET", "/api/sync")
        self.assertEqual(st_unauth, 401)

        # SQL Injection attempt
        st_sqli, _, _ = http_req(self.base, "POST", "/api/auth/login", {"email": "' OR 1=1 --", "password": "x"})
        self.assertIn(st_sqli, (400, 401))

        # Path traversal attempt
        st_trav, _, _ = http_req(self.base, "GET", "/../backend/server.py")
        self.assertIn(st_trav, (403, 404))

        # Rate limiter triggers 429 after 30 auth attempts
        got_429 = False
        for _ in range(34):
            code, _, _ = http_req(self.base, "POST", "/api/auth/login", {"email": "nobody@verbum.app", "password": "BadPassword1"})
            if code == 429:
                got_429 = True
                break
        self.assertTrue(got_429, "Rate limiter não bloqueou excesso de tentativas")

    def test_05_performance_and_external_apis(self):
        latencies = []
        for _ in range(40):
            t0 = time.perf_counter()
            st, _, _ = http_req(self.base, "GET", "/api/health")
            latencies.append((time.perf_counter() - t0) * 1000.0)
            self.assertEqual(st, 200)
        latencies.sort()
        avg_ms = sum(latencies) / len(latencies)
        p95_ms = latencies[int(len(latencies) * 0.95)]
        print(f"\n[PERF] 40 reqs /api/health -> avg={avg_ms:.2f}ms, p95={p95_ms:.2f}ms", flush=True)
        self.assertLess(p95_ms, 100.0)

        # Live external API check (Liturgia Diária + Bíblia Católica 73 livros)
        ua = "Mozilla/5.0 (compatible; Google-Agent; +https://developers.google.com/crawling/docs/crawlers-fetchers/google-agent)"
        req_lit = urllib.request.Request("https://liturgia.up.railway.app/v2/?dia=23&mes=11&ano=2026", headers={"User-Agent": ua})
        with urllib.request.urlopen(req_lit, timeout=10) as r:
            lit = json.loads(r.read().decode("utf-8"))
            self.assertEqual(lit["data"], "23/11/2026")
            self.assertTrue(len(lit["leituras"]["evangelho"]) >= 1)

        req_bib = urllib.request.Request("https://cdn.jsdelivr.net/gh/Dancrf/biblia-db@main/listalivros.json", headers={"User-Agent": ua})
        with urllib.request.urlopen(req_bib, timeout=10) as r:
            books = json.loads(r.read().decode("utf-8"))
            self.assertEqual(len(books), 73)



    def test_06_production_secret_failfast_and_smtp_mailer(self):
        from unittest.mock import MagicMock, patch
        from backend.security import get_secret_key
        from backend.mailer import send_password_reset_email

        old_env = os.environ.get("VERBUM_ENV")
        old_sec = os.environ.get("VERBUM_SESSION_SECRET")
        try:
            os.environ["VERBUM_ENV"] = "production"
            os.environ["VERBUM_SESSION_SECRET"] = ""
            with self.assertRaises(RuntimeError):
                get_secret_key()
            os.environ["VERBUM_SESSION_SECRET"] = "curta"
            with self.assertRaises(RuntimeError):
                get_secret_key()
        finally:
            if old_env is not None: os.environ["VERBUM_ENV"] = old_env
            if old_sec is not None: os.environ["VERBUM_SESSION_SECRET"] = old_sec

        # Test SMTP mailer delivery with mocked SMTP server
        os.environ["SMTP_HOST"] = "smtp.exemplo.local"
        os.environ["SMTP_PORT"] = "587"
        try:
            mock_smtp = MagicMock()
            with patch("smtplib.SMTP", return_value=mock_smtp):
                mock_smtp.__enter__.return_value = mock_smtp
                ok, status = send_password_reset_email("fiel@verbum.app", "654321")
                self.assertTrue(ok)
                self.assertEqual(status, "sent")
                mock_smtp.send_message.assert_called_once()
        finally:
            os.environ.pop("SMTP_HOST", None)
            os.environ.pop("SMTP_PORT", None)

    def test_07_frontend_pwa_xss_and_ios_plist(self):
        st, _, html = http_req(self.base, "GET", "/")
        self.assertEqual(st, 200)
        self.assertIn('rel="manifest" href="/manifest.webmanifest"', html)
        self.assertIn("navigator.serviceWorker.register('/sw.js')", html)
        self.assertIn("function escapeHtml(", html)
        self.assertIn("syncPreferencesToBackend", html)
        self.assertTrue(os.path.isfile(os.path.join(ROOT, "mobile", "ios", "Info.plist.template")))
        self.assertTrue(os.path.isfile(os.path.join(ROOT, "mobile", "ios", "PrivacyInfo.xcprivacy")))
        self.assertTrue(os.path.isfile(os.path.join(ROOT, "store-assets", "icons", "app-store-icon-1024.png")))


if __name__ == "__main__":
    unittest.main(verbosity=2)
