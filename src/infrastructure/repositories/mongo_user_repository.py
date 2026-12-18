"""MongoDB implementation of IUserRepository."""
from typing import Optional, Dict, Any
from uuid import UUID

from pymongo.database import Database
from pymongo.errors import DuplicateKeyError, PyMongoError

from ...core.entities.user import User
from ...core.interfaces.repositories.i_user_repository import IUserRepository
from ...core.results.result import Result
from ..database.mongo_connection import USERS


class MongoUserRepository(IUserRepository):
    """MongoDB implementation of IUserRepository; uniqueness enforced by a unique email index."""

    def __init__(self, database: Database):
        self._collection = database[USERS]

    @staticmethod
    def _to_document(entity: User) -> Dict[str, Any]:
        return {
            "_id": str(entity.id),
            "email": entity.email,
            "password_hash": entity.password_hash,
            "display_name": entity.display_name,
            "roles": list(entity.roles),
            "is_active": entity.is_active,
            "created_at": entity.created_at,
            "updated_at": entity.updated_at,
        }

    @staticmethod
    def _to_entity(doc: Dict[str, Any]) -> User:
        return User(
            id=UUID(doc["_id"]),
            email=doc["email"],
            password_hash=doc["password_hash"],
            display_name=doc.get("display_name"),
            roles=list(doc.get("roles") or ["user"]),
            is_active=doc.get("is_active", True),
            created_at=doc["created_at"],
            updated_at=doc["updated_at"],
        )

    def add(self, user: User) -> Result[User]:
        try:
            self._collection.insert_one(self._to_document(user))
            return Result.success(user)
        except DuplicateKeyError:
            return Result.failure(f"A user with email '{user.email}' already exists")
        except PyMongoError as exc:
            return Result.failure(f"Failed to add user: {exc}")

    def update(self, user: User) -> Result[User]:
        try:
            document = self._to_document(user)
            document.pop("_id")
            document.pop("created_at")

            result = self._collection.update_one({"_id": str(user.id)}, {"$set": document})
            if result.matched_count == 0:
                return Result.failure(f"User with ID {user.id} not found")

            return Result.success(self._to_entity(self._collection.find_one({"_id": str(user.id)})))
        except DuplicateKeyError:
            return Result.failure(f"A user with email '{user.email}' already exists")
        except PyMongoError as exc:
            return Result.failure(f"Failed to update user: {exc}")

    def get_by_id(self, user_id: UUID) -> Result[Optional[User]]:
        try:
            doc = self._collection.find_one({"_id": str(user_id)})
            return Result.success(self._to_entity(doc) if doc else None)
        except PyMongoError as exc:
            return Result.failure(f"Failed to get user: {exc}")

    def get_by_email(self, email: str) -> Result[Optional[User]]:
        try:
            doc = self._collection.find_one({"email": User.normalize_email(email)})
            return Result.success(self._to_entity(doc) if doc else None)
        except PyMongoError as exc:
            return Result.failure(f"Failed to get user: {exc}")

    def exists_by_email(self, email: str) -> Result[bool]:
        try:
            exists = self._collection.count_documents(
                {"email": User.normalize_email(email)}, limit=1
            ) > 0
            return Result.success(exists)
        except PyMongoError as exc:
            return Result.failure(f"Failed to check user existence: {exc}")
