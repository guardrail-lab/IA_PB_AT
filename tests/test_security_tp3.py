"""
Testes de segurança: autenticação, BOLA, validação de entrada, rate limit e rota sem token.

Usam os usuários "admin" e "cliente_fernanda" do banco (cada um dono de um ticket).
Cada teste manda um X-Forwarded-For próprio para não gastar a cota de rate limit dos outros.
"""
import sys
import time
from pathlib import Path

fastapi_dir = Path(__file__).resolve().parent.parent / "fastapi"
if str(fastapi_dir) not in sys.path:
    sys.path.insert(0, str(fastapi_dir))

from fastapi.testclient import TestClient
from main import app
from sqlite_populate import (
    ADMIN_USERNAME,
    ADMIN_PASSWORD_PLAIN,
    CUSTOMER_USERNAME,
    CUSTOMER_PASSWORD_PLAIN,
)

client = TestClient(app)


def _login(username: str, password: str, fwd_for: str) -> str:
    """Faz login e devolve o token."""
    resp = client.post(
        "/auth/token",
        data={"username": username, "password": password},
        headers={"X-Forwarded-For": fwd_for},
    )
    assert resp.status_code == 200, resp.text
    return resp.json()["access_token"]


# ------------------------------------------------------------------ #
# 1. Autenticação
# ------------------------------------------------------------------ #
def test_auth_second_user_valid_and_invalid_credentials():
    """Credenciais válidas de um segundo usuário (SQLite) autenticam; senha errada não."""
    ok = client.post(
        "/auth/token",
        data={"username": CUSTOMER_USERNAME, "password": CUSTOMER_PASSWORD_PLAIN},
        headers={"X-Forwarded-For": "10.0.0.1"},
    )
    assert ok.status_code == 200
    assert "access_token" in ok.json()

    bad = client.post(
        "/auth/token",
        data={"username": CUSTOMER_USERNAME, "password": "senha-errada-123"},
        headers={"X-Forwarded-For": "10.0.0.1"},
    )
    assert bad.status_code == 401
    assert "detail" in bad.json()


# ------------------------------------------------------------------ #
# 2. Autorização / BOLA
# ------------------------------------------------------------------ #
def test_bola_user_cannot_access_other_users_ticket():
    """O ticket 1 é do admin e o 2 é da cliente_fernanda; cada um só lê o seu, o do outro dá 403."""
    admin_token = _login(ADMIN_USERNAME, ADMIN_PASSWORD_PLAIN, "10.0.0.2")
    customer_token = _login(CUSTOMER_USERNAME, CUSTOMER_PASSWORD_PLAIN, "10.0.0.2")

    # admin acessando o próprio ticket (#1) -> 200
    resp_own = client.get("/tickets/1", headers={"Authorization": f"Bearer {admin_token}"})
    assert resp_own.status_code == 200
    assert resp_own.json()["owner_username"] == ADMIN_USERNAME

    # admin tentando acessar o ticket do cliente (#2) -> 403, conteúdo não exposto
    resp_bola = client.get("/tickets/2", headers={"Authorization": f"Bearer {admin_token}"})
    assert resp_bola.status_code == 403
    assert "cliente" not in resp_bola.text.lower() or "pertence" in resp_bola.json()["detail"].lower()
    assert "Cobrança duplicada" not in resp_bola.text

    # o cliente tentando acessar o ticket do admin (#1) -> 403
    resp_bola_2 = client.get("/tickets/1", headers={"Authorization": f"Bearer {customer_token}"})
    assert resp_bola_2.status_code == 403

    # o cliente acessando o próprio ticket (#2) -> 200
    resp_own_2 = client.get("/tickets/2", headers={"Authorization": f"Bearer {customer_token}"})
    assert resp_own_2.status_code == 200
    assert resp_own_2.json()["owner_username"] == CUSTOMER_USERNAME


# ------------------------------------------------------------------ #
# 3. Validação de entrada (Pydantic)
# ------------------------------------------------------------------ #
def test_validation_rejects_extra_fields_and_short_text():
    """Campo extra, texto curto demais e body sem "text" dão 422."""
    admin_token = _login(ADMIN_USERNAME, ADMIN_PASSWORD_PLAIN, "10.0.0.3")
    headers = {"Authorization": f"Bearer {admin_token}"}

    # Campo extra não permitido pelo schema
    resp_extra = client.post(
        "/predict",
        headers=headers,
        json={"text": "Preciso de ajuda com meu pedido.", "role": "admin"},
    )
    assert resp_extra.status_code == 422

    # Texto abaixo do tamanho mínimo exigido (min_length=3)
    resp_short = client.post("/predict", headers=headers, json={"text": "ab"})
    assert resp_short.status_code == 422

    # Payload sem o campo obrigatório "text"
    resp_missing = client.post("/predict", headers=headers, json={})
    assert resp_missing.status_code == 422


# ------------------------------------------------------------------ #
# 4. Rate limiting
# ------------------------------------------------------------------ #
def test_rate_limit_blocks_after_threshold():
    """/auth/token aceita 5 requisições por minuto por IP; a 6ª dá 429."""
    fwd_for = "203.0.113.77"  # IP exclusivo deste teste
    statuses = []
    for _ in range(6):
        resp = client.post(
            "/auth/token",
            data={"username": ADMIN_USERNAME, "password": ADMIN_PASSWORD_PLAIN},
            headers={"X-Forwarded-For": fwd_for},
        )
        statuses.append(resp.status_code)

    assert statuses[:5] == [200] * 5
    assert statuses[5] == 429


# ------------------------------------------------------------------ #
# 5. Rota protegida sem token
# ------------------------------------------------------------------ #
def test_protected_route_rejects_missing_token():
    """Sem Authorization, /tickets/{id} e /auth/me dão 401."""
    resp = client.get("/tickets/1")
    assert resp.status_code == 401
    assert resp.json()["detail"] != ""

    resp_me = client.get("/auth/me")
    assert resp_me.status_code == 401
