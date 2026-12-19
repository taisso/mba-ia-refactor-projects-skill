#!/usr/bin/env python3
"""Verificação independente do task-manager-api refatorado (escrita fora da execução da skill).

Sobe a app com banco temporário e fakes SMTP locais (aiosmtpd) e confere:
  - controle de acesso (mesmos checks da rodada anterior);
  - notificação de atribuição com SMTP configurado: entrega com acentos (sem TLS e com STARTTLS),
    fake fora do ar (a requisição não falha e a task é gravada uma vez), SMTP não configurado.

Uso:
  python3 check_project3.py <dir-do-projeto> <python-do-venv-do-projeto> <python-com-aiosmtpd>
Saída: uma linha OK/FAIL por check; código de saída 1 se algum falhar.
"""
import email
import email.policy
import json
import mailbox
import os
import signal
import socket
import sqlite3
import subprocess
import sys
import tempfile
import time
import urllib.error
import urllib.request

PROJECT, APP_PY, SMTP_PY = sys.argv[1:4]
WORK = tempfile.mkdtemp(prefix="check-p3-")
PORT = 5097
BASE = f"http://127.0.0.1:{PORT}"
PASSWORDS = {"joao@email.com": "Adm!n-1234", "maria@email.com": "Mar!a-1234", "pedro@email.com": "Ped!o-1234"}
RESULTS = []


def check(name, got, expected):
    ok = got == expected
    RESULTS.append(ok)
    print(f"{'OK  ' if ok else 'FAIL'} [P3] {name}: got {got!r}, expected {expected!r}")


def free_port():
    with socket.socket() as s:
        s.bind(("127.0.0.1", 0))
        return s.getsockname()[1]


def start(cmd, log, env=None):
    return subprocess.Popen(cmd, stdout=open(log, "w"), stderr=subprocess.STDOUT, env=env,
                            cwd=PROJECT, start_new_session=True)


def stop(proc):
    if proc and proc.poll() is None:
        os.killpg(proc.pid, signal.SIGTERM)
        proc.wait(timeout=10)


def wait_port(port, timeout=15):
    end = time.time() + timeout
    while time.time() < end:
        try:
            socket.create_connection(("127.0.0.1", port), timeout=0.5).close()
            return True
        except OSError:
            time.sleep(0.2)
    return False


def req(method, path, body=None, token=None):
    data = json.dumps(body).encode() if body is not None else None
    r = urllib.request.Request(BASE + path, data=data, method=method)
    if data is not None:
        r.add_header("Content-Type", "application/json")
    if token:
        r.add_header("Authorization", f"Bearer {token}")
    try:
        with urllib.request.urlopen(r, timeout=30) as resp:
            raw = resp.read()
            return resp.status, (json.loads(raw) if raw else None)
    except urllib.error.HTTPError as e:
        raw = e.read()
        try:
            return e.code, json.loads(raw)
        except ValueError:
            return e.code, raw.decode(errors="replace")


def login(email_addr, password=None):
    status, body = req("POST", "/login", {"email": email_addr, "password": password or PASSWORDS[email_addr]})
    return status, body


def token_of(email_addr):
    status, body = login(email_addr)
    assert status == 200, (email_addr, status, body)
    return body["token"]


def mails(maildir):
    if not os.path.isdir(os.path.join(maildir, "new")):
        return []
    box = mailbox.Maildir(maildir, create=False)
    return [email.message_from_bytes(box.get_bytes(k), policy=email.policy.default) for k in box.keys()]


def db_count(db_path, title):
    return sqlite3.connect(db_path).execute("select count(*) from tasks where title = ?", (title,)).fetchone()[0]


def base_env(db_path, **extra):
    env = {k: v for k, v in os.environ.items() if not k.startswith("SMTP_")}
    env.update({
        "DATABASE_URL": f"sqlite:///{db_path}", "SECRET_KEY": "check-secret", "PORT": str(PORT), "HOST": "127.0.0.1",
        "SEED_ADMIN_PASSWORD": PASSWORDS["joao@email.com"], "SEED_USER_PASSWORD": PASSWORDS["maria@email.com"],
        "SEED_MANAGER_PASSWORD": PASSWORDS["pedro@email.com"], "SMTP_FROM": "Task Manager <noreply@localhost>",
    })
    env.update(extra)
    return env


def run_app(tag, **smtp_env):
    db_path = os.path.join(WORK, f"{tag}.db")
    env = base_env(db_path, **smtp_env)
    seed = subprocess.run([APP_PY, "seed.py"], cwd=PROJECT, env=env, capture_output=True, text=True)
    assert seed.returncode == 0, seed.stderr
    log = os.path.join(WORK, f"app-{tag}.log")
    proc = start([APP_PY, "app.py"], log, env)
    assert wait_port(PORT), open(log).read()
    return proc, db_path, log


def ids_by_email():
    tok = token_of("joao@email.com")
    _, users = req("GET", "/users", token=tok)
    return {u["email"]: u["id"] for u in users}


# ---------------------------------------------------------------- controle de acesso
def access_checks():
    proc, db_path, _ = run_app("access")
    try:
        ids = ids_by_email()
        admin, maria = ids["joao@email.com"], ids["maria@email.com"]
        maria_tok = token_of("maria@email.com")
        check("anônimo PUT /users/<admin> {password}", req("PUT", f"/users/{admin}", {"password": "hacked99"})[0], 401)
        check("login com senha 'hacked99' recusado", login("joao@email.com", "hacked99")[0], 401)
        check("admin ainda loga com a senha original", login("joao@email.com")[0], 200)
        check("Maria PUT /users/<admin> {password} (outra conta)", req("PUT", f"/users/{admin}", {"password": "hacked99"}, maria_tok)[0], 403)
        check("Maria PUT /users/<própria> {role: admin}", req("PUT", f"/users/{maria}", {"role": "admin"}, maria_tok)[0], 403)
        check("Maria PUT /users/<própria> {name}", req("PUT", f"/users/{maria}", {"name": "Maria S."}, maria_tok)[0], 200)
        new_admin = {"name": "X", "email": "x@email.com", "password": "Xx!12345", "role": "admin"}
        check("anônimo POST /users {role: admin} negado (401/403)", req("POST", "/users", new_admin)[0] in (401, 403), True)
        check("Maria POST /users {role: admin}", req("POST", "/users", new_admin, maria_tok)[0], 403)
        _, users = req("GET", "/users", token=token_of("joao@email.com"))
        check("nenhuma conta x@email.com criada", any(u["email"] == "x@email.com" for u in users), False)
        admin_tok = token_of("joao@email.com")
        _, tasks = req("GET", "/tasks", token=admin_tok)
        admin_task = next(t["id"] for t in tasks if t.get("user_id") == admin)
        check("Maria DELETE /tasks/<task do admin>", req("DELETE", f"/tasks/{admin_task}", token=maria_tok)[0], 403)
        check("anônimo GET /tasks", req("GET", "/tasks")[0], 401)
        check("anônimo GET /reports/summary", req("GET", "/reports/summary")[0], 401)
        check("Maria POST /categories", req("POST", "/categories", {"name": "Nova"}, maria_tok)[0], 403)
        check("Maria GET /reports/user/<admin> (outro usuário)", req("GET", f"/reports/user/{admin}", token=maria_tok)[0], 403)
        status, own = req("GET", f"/users/{maria}/tasks", token=maria_tok)
        check("Maria GET /users/<própria>/tasks", status, 200)
        maria_ids = {r[0] for r in sqlite3.connect(db_path).execute("select id from tasks where user_id = ?", (maria,))}
        check("Maria recebe exatamente as próprias tasks (conferido no banco)", {t["id"] for t in own}, maria_ids)
        check("Maria GET /users/<admin>/tasks (outro usuário)", req("GET", f"/users/{admin}/tasks", token=maria_tok)[0], 403)
        check("admin GET /tasks (listagem global)", req("GET", "/tasks", token=admin_tok)[0], 200)
        check("Maria GET /tasks (listagem global é admin)", req("GET", "/tasks", token=maria_tok)[0], 403)
        check("Maria GET /reports/summary", req("GET", "/reports/summary", token=maria_tok)[0], 403)
        pedro_tok = token_of("pedro@email.com")
        check("Pedro DELETE /users/<maria> (outra conta)", req("DELETE", f"/users/{maria}", token=pedro_tok)[0], 403)
        check("Maria PUT /tasks/<task do admin> {status}", req("PUT", f"/tasks/{admin_task}", {"status": "done"}, maria_tok)[0], 403)
        check("Maria GET /users (lista admin)", req("GET", "/users", token=maria_tok)[0], 403)
        status, body = login("maria@email.com")
        check("resposta do login sem password", "password" in json.dumps(body), False)
        check("anônimo DELETE /users/<maria>", req("DELETE", f"/users/{maria}")[0], 401)
        check("token falso fake-jwt-token-1", req("GET", "/tasks", token="fake-jwt-token-1")[0], 401)
        check("admin troca senha da Maria", req("PUT", f"/users/{maria}", {"password": "Nova!1234"}, admin_tok)[0], 200)
        check("Maria loga com a nova senha", login("maria@email.com", "Nova!1234")[0], 200)
    finally:
        stop(proc)


# ---------------------------------------------------------------- notificação por SMTP
def smtp_checks():
    cert, key = os.path.join(WORK, "cert.pem"), os.path.join(WORK, "key.pem")
    subprocess.run(["openssl", "req", "-x509", "-newkey", "rsa:2048", "-nodes", "-keyout", key, "-out", cert, "-days", "1",
                    "-subj", "/CN=localhost", "-addext", "subjectAltName=DNS:localhost,IP:127.0.0.1"],
                   check=True, capture_output=True)
    title = "Revisão de código"

    def assign_flow(tag, maildir, **smtp_env):
        proc, db_path, log = run_app(tag, **smtp_env)
        try:
            ids = ids_by_email()
            tok = token_of("joao@email.com")
            status, task = req("POST", "/tasks", {"title": title, "user_id": ids["maria@email.com"]}, tok)
            put_status = req("PUT", f"/tasks/{task['id']}", {"user_id": ids["pedro@email.com"]}, tok)[0] if status == 201 else None
            time.sleep(0.5)
            return status, put_status, db_count(db_path, title), open(log).read(), mails(maildir) if maildir else []
        finally:
            stop(proc)

    # (a) entrega sem TLS
    maildir = os.path.join(WORK, "mail-plain")
    sport = free_port()
    fake = start([SMTP_PY, "-m", "aiosmtpd", "-n", "-l", f"127.0.0.1:{sport}", "-c", "aiosmtpd.handlers.Mailbox", maildir],
                 os.path.join(WORK, "smtp-plain.log"))
    assert wait_port(sport)
    try:
        status, put_status, count, _, msgs = assign_flow("smtp-plain", maildir, SMTP_HOST="127.0.0.1", SMTP_PORT=str(sport), SMTP_STARTTLS="0")
    finally:
        stop(fake)
    check("SMTP sem TLS: POST /tasks com user_id (Maria)", status, 201)
    check("SMTP sem TLS: PUT /tasks/<id> reatribui (Pedro)", put_status, 200)
    check("SMTP sem TLS: task gravada uma vez", count, 1)
    check("SMTP sem TLS: e-mails recebidos pelo fake", len(msgs), 2)
    by_to = {m["To"]: m for m in msgs}
    m = by_to.get("maria@email.com")
    check("SMTP sem TLS: assunto decodificado (Maria)", m["Subject"] if m else None, f"Nova task atribuída: {title}")
    check("SMTP sem TLS: corpo começa com 'Olá Maria Santos,'", m.get_content().splitlines()[0] if m else None, "Olá Maria Santos,")
    check("SMTP sem TLS: remetente vem de SMTP_FROM", m["From"] if m else None, "Task Manager <noreply@localhost>")
    check("SMTP sem TLS: e-mail da reatribuição para Pedro", "pedro@email.com" in by_to, True)

    # (a') entrega com STARTTLS verificado
    maildir = os.path.join(WORK, "mail-tls")
    sport = free_port()
    fake = start([SMTP_PY, "-m", "aiosmtpd", "-n", "-l", f"127.0.0.1:{sport}", "--tlscert", cert, "--tlskey", key,
                  "-c", "aiosmtpd.handlers.Mailbox", maildir], os.path.join(WORK, "smtp-tls.log"))
    assert wait_port(sport)
    try:
        status, _, count, _, msgs = assign_flow("smtp-tls", maildir, SMTP_HOST="localhost", SMTP_PORT=str(sport),
                                                SMTP_STARTTLS="1", SSL_CERT_FILE=cert)
    finally:
        stop(fake)
    check("SMTP STARTTLS: POST /tasks com user_id", status, 201)
    check("SMTP STARTTLS: e-mail recebido com assunto decodificado",
          [x["Subject"] for x in msgs if x["To"] == "maria@email.com"], [f"Nova task atribuída: {title}"])

    # (b) fake fora do ar
    sport = free_port()  # nada escutando
    status, put_status, count, log, _ = assign_flow("smtp-down", None, SMTP_HOST="127.0.0.1", SMTP_PORT=str(sport), SMTP_STARTTLS="0")
    check("SMTP fora do ar: POST /tasks com user_id", status, 201)
    check("SMTP fora do ar: PUT /tasks/<id> reatribui", put_status, 200)
    check("SMTP fora do ar: task gravada uma vez", count, 1)
    check("SMTP fora do ar: falha registrada no log", "Connection refused" in log or "ConnectionRefusedError" in log, True)

    # (c) não configurado
    status, put_status, count, log, _ = assign_flow("smtp-off", None)
    check("SMTP não configurado: POST /tasks com user_id", status, 201)
    check("SMTP não configurado: task gravada uma vez", count, 1)


if __name__ == "__main__":
    print(f"# check_project3.py — {time.strftime('%Y-%m-%d %H:%M:%S')} — dir temporário {WORK}")
    access_checks()
    smtp_checks()
    print(f"# {sum(RESULTS)}/{len(RESULTS)} checks OK")
    sys.exit(0 if all(RESULTS) else 1)
