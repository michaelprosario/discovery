"""Dependency wiring for the authentication system."""
from functools import lru_cache

from fastapi import Depends

from ...core.interfaces.providers.i_password_hasher import IPasswordHasher
from ...core.interfaces.providers.i_token_service import ITokenService
from ...core.services.auth_service import AuthService
from ...infrastructure.providers.bcrypt_password_hasher import BcryptPasswordHasher
from ...infrastructure.providers.jwt_token_service import JwtTokenService
from ...infrastructure.repositories.mongo_user_repository import MongoUserRepository
from ...infrastructure.repositories.mongo_refresh_token_repository import (
    MongoRefreshTokenRepository,
)
from ..auth.config import get_auth_settings


@lru_cache()
def get_password_hasher() -> IPasswordHasher:
    """Cached singleton password hasher."""
    return BcryptPasswordHasher()


@lru_cache()
def get_token_service() -> ITokenService:
    """Cached singleton JWT token service built from auth settings."""
    settings = get_auth_settings()
    return JwtTokenService(
        secret_key=settings.jwt_secret_key,
        algorithm=settings.jwt_algorithm,
        access_token_expire_minutes=settings.access_token_expire_minutes,
    )


def get_auth_service(
    hasher: IPasswordHasher = Depends(get_password_hasher),
    token_service: ITokenService = Depends(get_token_service),
) -> AuthService:
    """Build an AuthService bound to the shared MongoDB database."""
    from ...infrastructure.database.mongo_connection import get_database

    settings = get_auth_settings()
    db = get_database()
    return AuthService(
        user_repository=MongoUserRepository(db),
        refresh_token_repository=MongoRefreshTokenRepository(db),
        password_hasher=hasher,
        token_service=token_service,
        refresh_token_ttl_days=settings.refresh_token_expire_days,
    )
