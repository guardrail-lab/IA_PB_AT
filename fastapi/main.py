import sys
import os
from pathlib import Path

# Garante que os módulos locais em fastapi/ sejam encontrados
current_dir = Path(__file__).resolve().parent
if str(current_dir) not in sys.path:
    sys.path.insert(0, str(current_dir))

from fastapi import FastAPI, Request
from fastapi.middleware.cors import CORSMiddleware
from slowapi import _rate_limit_exceeded_handler
from slowapi.errors import RateLimitExceeded

from routes import health_router, auth_router, predict_router, tickets_router, classify_router
from sqlite_populate import populate
from rate_limit import limiter

# Cria e popula o banco SQLite na subida (pode rodar várias vezes sem duplicar)
populate()

app = FastAPI(
    title="Customer Support Ticket Intelligent API",
    description=(
        "API de tickets de suporte: health check, login com JWT, classificação "
        "de intenção (simulada e com modelo treinado) e consulta de tickets por ID (só o dono acessa)."
    ),
    version="3.0.0",
    docs_url="/docs",
    redoc_url="/redoc"
)

app.state.limiter = limiter
app.add_exception_handler(RateLimitExceeded, _rate_limit_exceeded_handler)

# CORS: allowlist explícita via env (padrão = só o front local de dev), nunca "*" com credentials
allowed_origins = [
    origin.strip()
    for origin in os.getenv("ALLOWED_ORIGINS", "http://localhost:3000").split(",")
    if origin.strip()
]
app.add_middleware(
    CORSMiddleware,
    allow_origins=allowed_origins,
    allow_credentials=True,
    allow_methods=["GET", "POST"],
    allow_headers=["Authorization", "Content-Type"],
)


# O ZAP apontou a falta de X-Content-Type-Options (Low), ver zap/scan_passivo_zap_TP3.md
@app.middleware("http")
async def add_security_headers(request: Request, call_next):
    response = await call_next(request)
    response.headers["X-Content-Type-Options"] = "nosniff"
    return response

# Rotas
app.include_router(health_router)
app.include_router(auth_router)
app.include_router(predict_router)
app.include_router(tickets_router)
app.include_router(classify_router)


@app.get("/", tags=["Root"])
async def root():
    """Links úteis da API."""
    return {
        "message": "Customer Support Ticket Intelligent API está em execução.",
        "docs": "/docs",
        "health": "/health",
        "auth": "/auth/token",
        "predict": "/predict",
        "classify": "/classify",
        "tickets": "/tickets/{ticket_id}"
    }


if __name__ == "__main__":
    import uvicorn
    uvicorn.run("main:app", host="0.0.0.0", port=8089, reload=True)
