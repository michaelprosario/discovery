"""MongoDB implementation of IRefreshTokenRepository."""
from datetime import datetime
from typing import Optional, Dict, Any
from uuid import UUID

from pymongo.database import Database
from pymongo.errors import PyMongoError

from ...core.entities.refresh_token import RefreshToken
from ...core.interfaces.repositories.i_refresh_token_repository import IRefreshTokenRepository
from ...core.results.result import Result
from ..database.mongo_connection import REFRESH_TOKENS


class MongoRefreshTokenRepository(IRefreshTokenRepository):
    """MongoDB implementation of IRefreshTokenRepository using pymongo."""

    def __init__(self, database: Database):
        self._collection = database[REFRESH_TOKENS]

    @staticmethod
    def _to_entity(doc: Dict[str, Any]) -> RefreshToken:
        return RefreshToken(
            id=UUID(doc["_id"]),
            user_id=UUID(doc["user_id"]),
            token_hash=doc["token_hash"],
            expires_at=doc["expires_at"],
            created_at=doc["created_at"],
            revoked_at=doc.get("revoked_at"),
            replaced_by=UUID(doc["replaced_by"]) if doc.get("replaced_by") else None,
        )

    def add(self, token: RefreshToken) -> Result[RefreshToken]:
        try:
            self._collection.insert_one({
                "_id": str(token.id),
                "user_id": str(token.user_id),
                "token_hash": token.token_hash,
                "expires_at": token.expires_at,
                "created_at": token.created_at,
                "revoked_at": token.revoked_at,
                "replaced_by": str(token.replaced_by) if token.replaced_by else None,
            })
            return Result.success(token)
        except PyMongoError as exc:
            return Result.failure(f"Failed to add refresh token: {exc}")

    def get_by_hash(self, token_hash: str) -> Result[Optional[RefreshToken]]:
        try:
            doc = self._collection.find_one({"token_hash": token_hash})
            return Result.success(self._to_entity(doc) if doc else None)
        except PyMongoError as exc:
            return Result.failure(f"Failed to get refresh token: {exc}")

    def update(self, token: RefreshToken) -> Result[RefreshToken]:
        try:
            result = self._collection.update_one(
                {"_id": str(token.id)},
                {"$set": {
                    "revoked_at": token.revoked_at,
                    "replaced_by": str(token.replaced_by) if token.replaced_by else None,
                }},
            )
            if result.matched_count == 0:
                return Result.failure(f"Refresh token {token.id} not found")

            return Result.success(self._to_entity(self._collection.find_one({"_id": str(token.id)})))
        except PyMongoError as exc:
            return Result.failure(f"Failed to update refresh token: {exc}")

    def revoke_all_for_user(self, user_id: UUID) -> Result[None]:
        try:
            self._collection.update_many(
                {"user_id": str(user_id), "revoked_at": None},
                {"$set": {"revoked_at": datetime.utcnow()}},
            )
            return Result.success(None)
        except PyMongoError as exc:
            return Result.failure(f"Failed to revoke tokens: {exc}")
