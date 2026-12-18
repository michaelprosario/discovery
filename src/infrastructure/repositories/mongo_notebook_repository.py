"""MongoDB implementation of INotebookRepository."""
from typing import Optional, List, Dict, Any
from uuid import UUID

from pymongo.database import Database
from pymongo.errors import PyMongoError

from ...core.entities.notebook import Notebook
from ...core.interfaces.repositories.i_notebook_repository import INotebookRepository
from ...core.queries.notebook_queries import ListNotebooksQuery
from ...core.results.result import Result
from ...core.value_objects.enums import SortOption, SortOrder
from ..database.mongo_connection import NOTEBOOKS, SOURCES, OUTPUTS


class MongoNotebookRepository(INotebookRepository):
    """
    MongoDB implementation of INotebookRepository using pymongo.

    Documents use the entity UUID (as a string) for ``_id``. Deleting a notebook
    cascades to its sources and outputs, replacing the former foreign-key
    ``ON DELETE CASCADE`` behavior.
    """

    _SORT_FIELDS = {
        SortOption.NAME: "name_lower",
        SortOption.CREATED_AT: "created_at",
        SortOption.UPDATED_AT: "updated_at",
        SortOption.SOURCE_COUNT: "source_count",
    }

    def __init__(self, database: Database):
        self._db = database
        self._collection = database[NOTEBOOKS]

    @staticmethod
    def _to_document(entity: Notebook) -> Dict[str, Any]:
        return {
            "_id": str(entity.id),
            "name": entity.name,
            "name_lower": entity.name.strip().lower(),
            "description": entity.description,
            "tags": list(entity.tags) if entity.tags else [],
            "created_by": entity.created_by,
            "created_at": entity.created_at,
            "updated_at": entity.updated_at,
            "source_count": entity.source_count,
            "output_count": entity.output_count,
        }

    @staticmethod
    def _to_entity(doc: Dict[str, Any]) -> Notebook:
        return Notebook(
            id=UUID(doc["_id"]),
            name=doc["name"],
            description=doc.get("description"),
            tags=list(doc.get("tags") or []),
            created_by=doc["created_by"],
            created_at=doc["created_at"],
            updated_at=doc["updated_at"],
            source_count=doc.get("source_count", 0),
            output_count=doc.get("output_count", 0),
        )

    @staticmethod
    def _build_filter(query: Optional[ListNotebooksQuery]) -> Dict[str, Any]:
        mongo_filter: Dict[str, Any] = {}
        if not query:
            return mongo_filter

        if query.tags:
            mongo_filter["tags"] = {"$in": list(query.tags)}

        date_filter: Dict[str, Any] = {}
        if query.date_from:
            date_filter["$gte"] = query.date_from
        if query.date_to:
            date_filter["$lte"] = query.date_to
        if date_filter:
            mongo_filter["created_at"] = date_filter

        return mongo_filter

    def add(self, notebook: Notebook) -> Result[Notebook]:
        try:
            if self._collection.count_documents({"_id": str(notebook.id)}, limit=1):
                return Result.failure(f"Notebook with ID {notebook.id} already exists")

            self._collection.insert_one(self._to_document(notebook))
            return Result.success(notebook)
        except PyMongoError as e:
            return Result.failure(f"Database error: {str(e)}")

    def update(self, notebook: Notebook) -> Result[Notebook]:
        try:
            document = self._to_document(notebook)
            document.pop("_id")
            # created_at / created_by are immutable after creation
            document.pop("created_at")
            document.pop("created_by")

            result = self._collection.update_one({"_id": str(notebook.id)}, {"$set": document})
            if result.matched_count == 0:
                return Result.failure(f"Notebook with ID {notebook.id} not found")

            return self._reload(notebook.id)
        except PyMongoError as e:
            return Result.failure(f"Database error: {str(e)}")

    def upsert(self, notebook: Notebook) -> Result[Notebook]:
        try:
            document = self._to_document(notebook)
            document.pop("_id")
            created_at = document.pop("created_at")
            created_by = document.pop("created_by")

            self._collection.update_one(
                {"_id": str(notebook.id)},
                {
                    "$set": document,
                    "$setOnInsert": {"created_at": created_at, "created_by": created_by},
                },
                upsert=True,
            )
            return self._reload(notebook.id)
        except PyMongoError as e:
            return Result.failure(f"Database error: {str(e)}")

    def _reload(self, notebook_id: UUID) -> Result[Notebook]:
        doc = self._collection.find_one({"_id": str(notebook_id)})
        if doc is None:
            return Result.failure(f"Notebook with ID {notebook_id} not found")
        return Result.success(self._to_entity(doc))

    def get_by_id(self, notebook_id: UUID) -> Result[Optional[Notebook]]:
        try:
            doc = self._collection.find_one({"_id": str(notebook_id)})
            return Result.success(self._to_entity(doc) if doc else None)
        except PyMongoError as e:
            return Result.failure(f"Database error: {str(e)}")

    def exists(self, notebook_id: UUID) -> Result[bool]:
        try:
            return Result.success(
                self._collection.count_documents({"_id": str(notebook_id)}, limit=1) > 0
            )
        except PyMongoError as e:
            return Result.failure(f"Database error: {str(e)}")

    def exists_by_name(self, name: str, exclude_id: Optional[UUID] = None) -> Result[bool]:
        try:
            mongo_filter: Dict[str, Any] = {"name_lower": name.strip().lower()}
            if exclude_id:
                mongo_filter["_id"] = {"$ne": str(exclude_id)}

            return Result.success(self._collection.count_documents(mongo_filter, limit=1) > 0)
        except PyMongoError as e:
            return Result.failure(f"Database error: {str(e)}")

    def delete(self, notebook_id: UUID) -> Result[None]:
        try:
            result = self._collection.delete_one({"_id": str(notebook_id)})
            if result.deleted_count == 0:
                return Result.failure(f"Notebook with ID {notebook_id} not found")

            # Cascade to children (no foreign keys in MongoDB)
            self._db[SOURCES].delete_many({"notebook_id": str(notebook_id)})
            self._db[OUTPUTS].delete_many({"notebook_id": str(notebook_id)})
            return Result.success(None)
        except PyMongoError as e:
            return Result.failure(f"Database error: {str(e)}")

    def get_all(self, query: Optional[ListNotebooksQuery] = None) -> Result[List[Notebook]]:
        try:
            cursor = self._collection.find(self._build_filter(query))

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

    def count(self, query: Optional[ListNotebooksQuery] = None) -> Result[int]:
        try:
            return Result.success(self._collection.count_documents(self._build_filter(query)))
        except PyMongoError as e:
            return Result.failure(f"Database error: {str(e)}")
