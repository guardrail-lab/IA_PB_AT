"""Limiter do slowapi. Fica em módulo separado para evitar import circular entre main.py e routes/auth.py."""
from fastapi import Request
from slowapi import Limiter
from slowapi.util import get_remote_address


def rate_limit_key(request: Request) -> str:
    """Usa o X-Forwarded-For se vier, senão o IP da conexão. Nos testes isso separa a cota de cada teste."""
    forwarded = request.headers.get("X-Forwarded-For")
    return forwarded if forwarded else get_remote_address(request)


limiter = Limiter(key_func=rate_limit_key)
