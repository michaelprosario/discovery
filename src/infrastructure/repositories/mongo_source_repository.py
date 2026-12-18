"""MongoDB implementation of ISourceRepository."""
from datetime import datetime
from typing import Optional, List, Dict, Any
from uuid import UUID

from pymongo.database import Database
from pymongo.errors import PyMongoError

from ...core.entities.source import Source
from ...core.interfaces.repositories.i_source_repository import ISourceRepository
from ...core.queries.source_queries import ListSourcesQuery
from ...core.results.result import Result
from ...core.value_objects.enums import SourceType, FileType, SortOption, SortOrder
from ..database.mongo_connection import SOURCES


class MongoSourceRepository(ISourceRepository):
    """
    MongoDB implementation of ISourceRepository using pymongo.

    Sources are soft-deleted by setting ``deleted_at``; reads exclude them
    unless explicitly requested.
    """

    _SORT_FIELDS = {
        SortOption.NAME: "name",
        SortOption.CREATED_AT: "created_at",
        SortOption.UPDATED_AT: "updated_at",
    }

    def __init__(self, database: Database):
        self._collection = database[SOURCES]

    @staticmethod
    def _to_document(entity: Source) -> Dict[str, Any]:
        return {
            "_id": str(entity.id),
            "notebook_id": str(entity.notebook_id),
            "name": entity.name,
            "source_type": entity.source_type.value,
            "file_type": entity.file_type.value if entity.file_type else None,
            "url": entity.url,
            "file_path": entity.file_path,
            "file_size": entity.file_size,
            "content_hash": entity.content_hash,
            "extracted_text": entity.extracted_text,
            "metadata": entity.metadata or {},
            "created_by": entity.created_by,
            "created_at": entity.created_at,
            "updated_at": entity.updated_at,
            "deleted_at": entity.deleted_at,
        }

    @staticmethod
    def _to_entity(doc: Dict[str, Any]) -> Source:
        return Source(
            id=UUID(doc["_id"]),
            notebook_id=UUID(doc["notebook_id"]),
            name=doc["name"],
            source_type=SourceType(doc["source_type"]),
            file_type=FileType(doc["file_type"]) if doc.get("file_type") else None,
            url=doc.get("url"),
            file_path=doc.get("file_path"),
            file_size=doc.get("file_size"),
            content_hash=doc["content_hash"],
            extracted_text=doc.get("extracted_text", ""),
            metadata=dict(doc.get("metadata") or {}),
            created_by=doc["created_by"],
            created_at=doc["created_at"],
            updated_at=doc["updated_at"],
            deleted_at=doc.get("deleted_at"),
        )

    def _reload(self, source_id: UUID) -> Result[Source]:
        doc = self._collection.find_one({"_id": str(source_id)})
        if doc is None:
            return Result.failure(f"Source with ID {source_id} not found")
        return Result.success(self._to_entity(doc))

    def add(self, source: Source) -> Result[Source]:
        try:
            if self._collection.count_documents({"_id": str(source.id)}, limit=1):
                return Result.failure(f"Source with ID {source.id} already exists")

            self._collection.insert_one(self._to_document(source))
            return Result.success(source)
        except PyMongoError as e:
            return Result.failure(f"Database error: {str(e)}")

    def update(self, source: Source) -> Result[Source]:
        try:
            document = self._to_document(source)
            document.pop("_id")
            document.pop("created_at")
            document.pop("created_by")

            result = self._collection.update_one({"_id": str(source.id)}, {"$set": document})
            if result.matched_count == 0:
                return Result.failure(f"Source with ID {source.id} not found")

            return self._reload(source.id)
        except PyMongoError as e:
            return Result.failure(f"Database error: {str(e)}")

    def upsert(self, source: Source) -> Result[Source]:
        try:
            document = self._to_document(source)
            document.pop("_id")
            created_at = document.pop("created_at")
            created_by = document.pop("created_by")

            self._collection.update_one(
                {"_id": str(source.id)},
                {
                    "$set": document,
                    "$setOnInsert": {"created_at": created_at, "created_by": created_by},
                },
                upsert=True,
            )
            return self._reload(source.id)
        except PyMongoError as e:
            return Result.failure(f"Database error: {str(e)}")

    def get_by_id(self, source_id: UUID, include_deleted: bool = False) -> Result[Optional[Source]]:
        try:
            mongo_filter: Dict[str, Any] = {"_id": str(source_id)}
            if not include_deleted:
                mongo_filter["deleted_at"] = None

            doc = self._collection.find_one(mongo_filter)
            return Result.success(self._to_entity(doc) if doc else None)
        except PyMongoError as e:
            return Result.failure(f"Database error: {str(e)}")

    def exists(self, source_id: UUID, include_deleted: bool = False) -> Result[bool]:
        try:
            mongo_filter: Dict[str, Any] = {"_id": str(source_id)}
            if not include_deleted:
                mongo_filter["deleted_at"] = None

            return Result.success(self._collection.count_documents(mongo_filter, limit=1) > 0)
        except PyMongoError as e:
            return Result.failure(f"Database error: {str(e)}")

    def get_by_notebook(
        self, notebook_id: UUID, query: Optional[ListSourcesQuery] = None
    ) -> Result[List[Source]]:
        try:
            mongo_filter: Dict[str, Any] = {"notebook_id": str(notebook_id)}

            if not query or not query.include_deleted:
                mongo_filter["deleted_at"] = None

            if query:
                if query.source_types:
                    mongo_filter["source_type"] = {"$in": [st.value for st in query.source_types]}
                if query.file_types:
                    mongo_filter["file_type"] = {"$in": [ft.value for ft in query.file_types]}

            cursor = self._collection.find(mongo_filter)

            if query:
                sort_field = self._SORT_FIELDS.get(query.sort_by, "created_at")
                direction = -1 if query.sort_order == SortOrder.DESC else 1
                cursor = cursor.sort([(sort_field, direction), ("_id", 1)])

                if query.offset:
                    cursor = cursor.skip(query.offset)
                if query.limit:
                    cursor = cursor.limit(query.limit)

            return Result.success([self._to_entity(doc) for doc in cursor])
        except PyMongoError as e:
            return Result.failure(f"Database error: {str(e)}")

    def get_by_content_hash(self, notebook_id: UUID, content_hash: str) -> Result[Optional[Source]]:
        try:
            doc = self._collection.find_one({
                "notebook_id": str(notebook_id),
                "content_hash": content_hash,
                "deleted_at": None,
            })
            return Result.success(self._to_entity(doc) if doc else None)
        except PyMongoError as e:
            return Result.failure(f"Database error: {str(e)}")

    def soft_delete(self, source_id: UUID) -> Result[None]:
        try:
            now = datetime.utcnow()
            result = self._collection.update_one(
                {"_id": str(source_id), "deleted_at": None},
                {"$set": {"deleted_at": now, "updated_at": now}},
            )
            if result.matched_count == 0:
                if self._collection.count_documents({"_id": str(source_id)}, limit=1):
                    return Result.failure(f"Source with ID {source_id} is already deleted")
                return Result.failure(f"Source with ID {source_id} not found")

            return Result.success(None)
        except PyMongoError as e:
            return Result.failure(f"Database error: {str(e)}")

    def delete(self, source_id: UUID) -> Result[None]:
        try:
            result = self._collection.delete_one({"_id": str(source_id)})
            if result.deleted_count == 0:
                return Result.failure(f"Source with ID {source_id} not found")

            return Result.success(None)
        except PyMongoError as e:
            return Result.failure(f"Database error: {str(e)}")

    def count(self, notebook_id: UUID, include_deleted: bool = False) -> Result[int]:
        try:
            mongo_filter: Dict[str, Any] = {"notebook_id": str(notebook_id)}
            if not include_deleted:
                mongo_filter["deleted_at"] = None

            return Result.success(self._collection.count_documents(mongo_filter))
        except PyMongoError as e:
            return Result.failure(f"Database error: {str(e)}")
