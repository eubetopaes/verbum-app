import json
import mimetypes
import os
import secrets
import urllib.parse
import urllib.request
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

try:
    from .db import VerbumDB
    from .mailer import send_password_reset_email
    from .security import (
        RateLimiter,
        create_signed_token,
        hash_password,
        hash_token,
        log_event,
        security_headers,
        validate_day_key,
        validate_email,
        validate_name,
        validate_password,
        verify_password,
        verify_signed_token,
    )
except ImportError:
    from db import VerbumDB
    from mailer import send_password_reset_email
    from security import (
        RateLimiter,
        create_signed_token,
        hash_password,
        hash_token,
        log_event,
        security_headers,
        validate_day_key,
        validate_email,
        validate_name,
        validate_password,
        verify_password,
        verify_signed_token,
    )

MAX_BODY_BYTES = 65536
ALLOWED_FONTS = {"sm", "md", "lg"}


def make_handler(db: VerbumDB, limiter: RateLimiter, static_dir: str, allowed_origin: str):
    class VerbumHandler(BaseHTTPRequestHandler):
        protocol_version = "HTTP/1.1"

        def log_message(self, format, *args):
            # Routed through structured JSON logger instead of stderr noise
            pass

        def _client_ip(self) -> str:
            fwd = self.headers.get("X-Forwarded-For", "").split(",")[0].strip()
            return fwd or (self.client_address[0] if self.client_address else "unknown")

        def _send_json(self, status: int, payload: dict):
            body = json.dumps(payload, ensure_ascii=False).encode("utf-8")
            self.send_response(status)
            self.send_header("Content-Type", "application/json; charset=utf-8")
            self.send_header("Content-Length", str(len(body)))
            self.send_header("Cache-Control", "no-store")
            self.send_header("Access-Control-Allow-Origin", allowed_origin)
            self.send_header("Access-Control-Allow-Headers", "Content-Type, Authorization")
            self.send_header("Access-Control-Allow-Methods", "GET, POST, PUT, DELETE, OPTIONS")
            for k, v in security_headers().items():
                self.send_header(k, v)
            self.end_headers()
            self.wfile.write(body)

        def _read_json(self) -> tuple[dict | None, str | None]:
            try:
                length = int(self.headers.get("Content-Length", "0"))
            except ValueError:
                return None, "Cabeçalho Content-Length inválido."
            if length < 0 or length > MAX_BODY_BYTES:
                return None, "Corpo da requisição excede o limite permitido."
            if length == 0:
                return {}, None
            raw = self.rfile.read(length)
            try:
                data = json.loads(raw.decode("utf-8"))
                if not isinstance(data, dict):
                    return None, "Payload JSON deve ser um objeto."
                return data, None
            except Exception:
                return None, "JSON malformado."

        def _authenticate(self) -> tuple[dict | None, str | None]:
            auth_header = self.headers.get("Authorization", "")
            if not auth_header.startswith("Bearer "):
                return None, None
            raw_token = auth_header[7:].strip()
            payload = verify_signed_token(raw_token)
            if not payload:
                return None, None
            uid = int(payload.get("uid", 0))
            t_hash = hash_token(raw_token)
            if not db.is_session_active(t_hash, uid):
                return None, None
            user = db.get_user_by_id(uid)
            return user, t_hash

        def do_OPTIONS(self):
            self.send_response(204)
            self.send_header("Access-Control-Allow-Origin", allowed_origin)
            self.send_header("Access-Control-Allow-Headers", "Content-Type, Authorization")
            self.send_header("Access-Control-Allow-Methods", "GET, POST, PUT, DELETE, OPTIONS")
            self.send_header("Content-Length", "0")
            self.end_headers()

        def do_GET(self):
            parsed = urllib.parse.urlparse(self.path)
            path = parsed.path
            ip = self._client_ip()

            if path.startswith("/api/"):
                if not limiter.allow(f"api:{ip}", 180, 60):
                    return self._send_json(429, {"error": "Muitas requisições. Aguarde um instante."})

                if path == "/api/health":
                    ok = db.health_check()
                    return self._send_json(200 if ok else 503, {"status": "ok" if ok else "degraded", "service": "verbum-api", "version": "1.0.0"})

                if path == "/api/auth/me":
                    user, _ = self._authenticate()
                    if not user:
                        return self._send_json(401, {"error": "Sessão inválida ou expirada."})
                    return self._send_json(200, {"user": user, "preferences": db.get_preferences(user["id"])})

                if path == "/api/sync":
                    user, _ = self._authenticate()
                    if not user:
                        return self._send_json(401, {"error": "Autenticação necessária."})
                    return self._send_json(200, db.get_all_user_sync(user["id"]))

                if path == "/api/user/export":
                    user, _ = self._authenticate()
                    if not user:
                        return self._send_json(401, {"error": "Autenticação necessária."})
                    db.write_audit(user["id"], "user_export", ip)
                    return self._send_json(200, {"account": user, "data": db.get_all_user_sync(user["id"])})

                if path == "/api/liturgy":
                    qs = urllib.parse.parse_qs(parsed.query)
                    dia = (qs.get("dia", [""])[0]).zfill(2)
                    mes = (qs.get("mes", [""])[0]).zfill(2)
                    ano = qs.get("ano", [""])[0]
                    if not (dia.isdigit() and mes.isdigit() and ano.isdigit() and len(ano) == 4):
                        return self._send_json(400, {"error": "Parâmetros dia, mes e ano inválidos."})
                    try:
                        upstream = f"https://liturgia.up.railway.app/v2/?dia={dia}&mes={mes}&ano={ano}"
                        req = urllib.request.Request(upstream, headers={"User-Agent": "VERBUM-App/1.0"})
                        with urllib.request.urlopen(req, timeout=8) as r:
                            return self._send_json(200, json.loads(r.read().decode("utf-8")))
                    except Exception as exc:
                        log_event("warn", "liturgy_upstream_error", error=str(exc))
                        return self._send_json(502, {"error": "Serviço externo de liturgia temporariamente indisponível."})

                return self._send_json(404, {"error": "Endpoint não encontrado."})

            # Serve static PWA frontend safely (prevent path traversal)
            rel = "index.html" if path in ("", "/") else path.lstrip("/")
            full = os.path.realpath(os.path.join(static_dir, rel))
            root_real = os.path.realpath(static_dir)
            if not full.startswith(root_real + os.sep) and full != root_real:
                return self._send_json(403, {"error": "Acesso negado."})
            if not os.path.isfile(full):
                return self._send_json(404, {"error": "Arquivo não encontrado."})
            with open(full, "rb") as f:
                data = f.read()
            ctype = mimetypes.guess_type(full)[0] or "application/octet-stream"
            if full.endswith(".webmanifest"):
                ctype = "application/manifest+json; charset=utf-8"
            self.send_response(200)
            self.send_header("Content-Type", ctype)
            self.send_header("Content-Length", str(len(data)))
            for k, v in security_headers().items():
                self.send_header(k, v)
            self.end_headers()
            self.wfile.write(data)

        def do_POST(self):
            path = urllib.parse.urlparse(self.path).path
            ip = self._client_ip()
            if not limiter.allow(f"auth:{ip}", 30, 60):
                return self._send_json(429, {"error": "Limite de tentativas excedido. Tente novamente em 1 minuto."})

            body, err = self._read_json()
            if err:
                return self._send_json(400, {"error": err})

            if path == "/api/auth/register":
                name = validate_name(body.get("name", ""))
                email = validate_email(body.get("email", ""))
                ok_pw, pw_msg = validate_password(body.get("password", ""))
                if not name:
                    return self._send_json(400, {"error": "Informe um nome válido (2 a 80 caracteres)."})
                if not email:
                    return self._send_json(400, {"error": "Informe um e-mail válido."})
                if not ok_pw:
                    return self._send_json(400, {"error": pw_msg})

                pw_hash, pw_salt = hash_password(body["password"])
                user = db.create_user(name, email, pw_hash, pw_salt)
                if not user:
                    return self._send_json(409, {"error": "Já existe uma conta cadastrada com este e-mail."})

                token, exp = create_signed_token(user["id"])
                db.create_session(hash_token(token), user["id"], exp, ip, self.headers.get("User-Agent", ""))
                db.write_audit(user["id"], "register", ip)
                log_event("info", "user_registered", user_id=user["id"])
                return self._send_json(201, {"user": user, "token": token, "expiresAt": exp})

            if path == "/api/auth/login":
                email = validate_email(body.get("email", ""))
                password = body.get("password", "")
                if not email or not isinstance(password, str) or not password:
                    return self._send_json(400, {"error": "Informe e-mail e senha."})
                record = db.get_user_by_email(email)
                if not record or not verify_password(password, record["password_hash"], record["password_salt"]):
                    db.write_audit(record["id"] if record else None, "login_failed", ip, email)
                    return self._send_json(401, {"error": "E-mail ou senha inválidos."})

                token, exp = create_signed_token(record["id"])
                db.create_session(hash_token(token), record["id"], exp, ip, self.headers.get("User-Agent", ""))
                db.write_audit(record["id"], "login_success", ip)
                user = {"id": record["id"], "name": record["name"], "email": record["email"], "created_at": record["created_at"]}
                return self._send_json(200, {"user": user, "token": token, "expiresAt": exp, "preferences": db.get_preferences(record["id"])})

            if path == "/api/auth/logout":
                user, t_hash = self._authenticate()
                if not user or not t_hash:
                    return self._send_json(401, {"error": "Sessão inválida."})
                db.revoke_session(t_hash)
                db.write_audit(user["id"], "logout", ip)
                return self._send_json(200, {"ok": True, "message": "Sessão encerrada com segurança."})

            if path == "/api/auth/forgot-password":
                email = validate_email(body.get("email", ""))
                if not email:
                    return self._send_json(400, {"error": "Informe um e-mail válido."})
                record = db.get_user_by_email(email)
                resp = {"ok": True, "message": "Se o e-mail estiver cadastrado, um código de recuperação foi gerado."}
                if record:
                    code = f"{secrets.randbelow(900000) + 100000}"
                    db.create_password_reset(record["id"], hash_token(code), ttl_seconds=900)
                    sent, mail_status = send_password_reset_email(email, code)
                    db.write_audit(record["id"], "password_reset_requested", ip, f"mail={mail_status}")
                    if not sent and mail_status != "smtp_not_configured":
                        log_event("error", "smtp_send_failed", detail=mail_status)
                    if os.environ.get("VERBUM_ENV") == "test":
                        resp["testResetCode"] = code
                        resp["mailStatus"] = mail_status
                return self._send_json(200, resp)

            if path == "/api/auth/reset-password":
                email = validate_email(body.get("email", ""))
                code = str(body.get("code", "")).strip()
                ok_pw, pw_msg = validate_password(body.get("newPassword", ""))
                if not email or len(code) != 6 or not code.isdigit():
                    return self._send_json(400, {"error": "Informe e-mail e código de 6 dígitos válidos."})
                if not ok_pw:
                    return self._send_json(400, {"error": pw_msg})
                record = db.get_user_by_email(email)
                if not record:
                    return self._send_json(400, {"error": "Código inválido ou expirado."})
                new_hash, new_salt = hash_password(body["newPassword"])
                ok = db.consume_password_reset(record["id"], hash_token(code), new_hash, new_salt)
                if not ok:
                    return self._send_json(400, {"error": "Código inválido ou expirado."})
                db.write_audit(record["id"], "password_reset_completed", ip)
                return self._send_json(200, {"ok": True, "message": "Senha redefinida com sucesso. Faça login novamente."})

            return self._send_json(404, {"error": "Endpoint não encontrado."})

        def do_PUT(self):
            path = urllib.parse.urlparse(self.path).path
            ip = self._client_ip()
            if not limiter.allow(f"api:{ip}", 180, 60):
                return self._send_json(429, {"error": "Muitas requisições."})

            user, _ = self._authenticate()
            if not user:
                return self._send_json(401, {"error": "Autenticação necessária."})

            body, err = self._read_json()
            if err:
                return self._send_json(400, {"error": err})

            if path == "/api/sync/day":
                day_key = body.get("dayKey", "")
                if not validate_day_key(day_key):
                    return self._send_json(400, {"error": "Formato de data inválido (esperado YYYY-MM-DD)."})
                highlights = body.get("highlights", [])
                notes = body.get("notes", {})
                commitments = body.get("commitments", {})
                if not isinstance(highlights, list) or not isinstance(notes, dict) or not isinstance(commitments, dict):
                    return self._send_json(400, {"error": "Estrutura de dados inválida."})
                db.upsert_day_data(user["id"], day_key, highlights[:50], notes, commitments)
                return self._send_json(200, {"ok": True, "dayKey": day_key})

            if path == "/api/preferences":
                font_size = body.get("fontSize", "md")
                vesper_mode = bool(body.get("vesperMode", False))
                if font_size not in ALLOWED_FONTS:
                    return self._send_json(400, {"error": "Tamanho de fonte inválido."})
                db.set_preferences(user["id"], font_size, vesper_mode)
                return self._send_json(200, {"ok": True, "preferences": {"fontSize": font_size, "vesperMode": vesper_mode}})

            return self._send_json(404, {"error": "Endpoint não encontrado."})

        def do_DELETE(self):
            path = urllib.parse.urlparse(self.path).path
            ip = self._client_ip()
            if path != "/api/auth/account":
                return self._send_json(404, {"error": "Endpoint não encontrado."})
            user, _ = self._authenticate()
            if not user:
                return self._send_json(401, {"error": "Autenticação necessária."})
            body, err = self._read_json()
            if err:
                return self._send_json(400, {"error": err})
            password = body.get("password", "")
            record = db.get_user_by_email(user["email"])
            if not record or not verify_password(password, record["password_hash"], record["password_salt"]):
                return self._send_json(403, {"error": "Confirmação de senha incorreta."})
            db.delete_user(user["id"])
            db.write_audit(None, "account_deleted", ip, user["email"])
            return self._send_json(200, {"ok": True, "message": "Conta e dados pessoais excluídos permanentemente."})

    return VerbumHandler


def create_server(host: str = "0.0.0.0", port: int = 8080, db_path: str | None = None, static_dir: str | None = None):
    root = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
    db_file = db_path or os.environ.get("VERBUM_DB_PATH", os.path.join(root, "backend", "data", "verbum.db"))
    web_dir = static_dir or os.path.join(root, "frontend")
    allowed_origin = os.environ.get("VERBUM_CORS_ORIGIN", "*")
    db = VerbumDB(db_file)
    limiter = RateLimiter()
    handler = make_handler(db, limiter, web_dir, allowed_origin)
    server = ThreadingHTTPServer((host, port), handler)
    server.db = db
    server.limiter = limiter
    return server


if __name__ == "__main__":
    port = int(os.environ.get("PORT", "8080"))
    srv = create_server(port=port)
    log_event("info", "server_started", port=port)
    try:
        srv.serve_forever()
    except KeyboardInterrupt:
        srv.server_close()
