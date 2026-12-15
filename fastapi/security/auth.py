import os
from datetime import datetime, timedelta, timezone
from typing import Optional
import bcrypt
import jwt
from fastapi import Depends, HTTPException, status
from fastapi.security import OAuth2PasswordBearer

from models.schemas import User, UserInDB
from sqlite_database import DB_PATH, get_user_by_username

# Segredo do JWT: vem da variável JWT_SECRET_KEY; o valor padrão é só para desenvolvimento
SECRET_KEY = os.getenv("JWT_SECRET_KEY", "pb_infnet_super_secret_jwt_key_2026_x9a8b7c6")
ALGORITHM = "HS256"
ACCESS_TOKEN_EXPIRE_MINUTES = 60

# tokenUrl aponta para POST /auth/token
oauth2_scheme = OAuth2PasswordBearer(tokenUrl="auth/token")


def get_password_hash(password: str) -> str:
    """Gera o hash seguro de uma senha usando bcrypt."""
    pwd_bytes = password.encode("utf-8")[:72]
    salt = bcrypt.gensalt()
    return bcrypt.hashpw(pwd_bytes, salt).decode("utf-8")


def verify_password(plain_password: str, hashed_password: str) -> bool:
    """Verifica se a senha em texto plano corresponde ao hash armazenado."""
    pwd_bytes = plain_password.encode("utf-8")[:72]
    return bcrypt.checkpw(pwd_bytes, hashed_password.encode("utf-8"))


# Usuários ficam no SQLite. A senha do admin é usada pelos testes.
ADMIN_PASSWORD_PLAIN = "AdminInfnet2026!"

# USERS_DB é o caminho do banco; o parâmetro `db` de get_user/authenticate_user é ignorado
USERS_DB = DB_PATH


def get_user(db, username: str) -> Optional[UserInDB]:
    """Busca o usuário no SQLite."""
    row = get_user_by_username(username, db_path=DB_PATH)
    if row is None:
        return None
    return UserInDB(
        username=row["username"],
        email=row["email"],
        full_name=row["full_name"],
        disabled=bool(row["disabled"]),
        hashed_password=row["hashed_password"],
    )


def authenticate_user(db, username: str, password: str) -> Optional[UserInDB]:
    """Confere usuário e senha."""
    user = get_user(db, username)
    if not user:
        return None
    if not verify_password(password, user.hashed_password):
        return None
    return user


def create_access_token(data: dict, expires_delta: Optional[timedelta] = None) -> str:
    """Gera o JWT com expiração."""
    to_encode = data.copy()
    now_utc = datetime.now(timezone.utc)
    if expires_delta:
        expire = now_utc + expires_delta
    else:
        expire = now_utc + timedelta(minutes=ACCESS_TOKEN_EXPIRE_MINUTES)
    to_encode.update({"exp": expire, "iat": now_utc})
    encoded_jwt = jwt.encode(to_encode, SECRET_KEY, algorithm=ALGORITHM)
    return encoded_jwt


def verify_token(token: str) -> Optional[str]:
    """Valida o JWT e devolve o 'sub' (username), ou None."""
    try:
        payload = jwt.decode(token, SECRET_KEY, algorithms=[ALGORITHM])
        username: str = payload.get("sub")
        return username
    except jwt.PyJWTError:
        return None


async def get_token_user(token: str = Depends(oauth2_scheme)) -> User:
    """Dependência que devolve o usuário do token."""
    credentials_exception = HTTPException(
        status_code=status.HTTP_401_UNAUTHORIZED,
        detail="Credenciais inválidas ou token expirado/ausente",
        headers={"WWW-Authenticate": "Bearer"},
    )

    username = verify_token(token)
    if username is None:
        raise credentials_exception
    user = get_user(USERS_DB, username)
    if user is None:
        raise credentials_exception
    if user.disabled:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Usuário inativo"
        )
    return User(
        username=user.username,
        email=user.email,
        full_name=user.full_name,
        disabled=user.disabled
    )