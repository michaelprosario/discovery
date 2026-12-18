"""MongoDB implementation of IOutputRepository."""
import re
from typing import Optional, List, Dict, Any
from uuid import UUID

from pymongo.database import Database
from pymongo.errors import PyMongoError

from ...core.entities.output import Output
from ...core.interfaces.repositories.i_output_repository import IOutputRepository
from ...core.queries.output_queries import (
    ListOutputsByNotebookQuery,
    ListAllOutputsQuery,
    SearchOutputsQuery,
)
from ...core.results.result import Result
from ...core.value_objects.enums import SortOption, SortOrder, OutputType, OutputStatus
from ..database.mongo_connection import OUTPUTS


class MongoOutputRepository(IOutputRepository):
    """MongoDB implementation of IOutputRepository using pymongo."""

    _SORT_FIELDS = {
        SortOption.NAME: "title",
        SortOption.CREATED_AT: "created_at",
        SortOption.UPDATED_AT: "updated_at",
    }

    def __init__(self, database: Database):
        self._collection = database[OUTPUTS]

    @staticmethod
    def _to_document(entity: Output) -> Dict[str, Any]:
        return {
            "_id": str(entity.id),
            "notebook_id": str(entity.notebook_id),
            "title": entity.title,
            "content": entity.content,
            "output_type": entity.output_type.value,
            "status": entity.status.value,
            "prompt": entity.prompt,
            "template_name": entity.template_name,
            "metadata": entity.metadata or {},
            "source_references": list(entity.source_references or []),
            "word_count": entity.word_count,
            "created_by": entity.created_by,
            "created_at": entity.created_at,
            "updated_at": entity.updated_at,
            "completed_at": entity.completed_at,
        }

    @staticmethod
    def _to_entity(doc: Dict[str, Any]) -> Output:
        return Output(
            id=UUID(doc["_id"]),
            notebook_id=UUID(doc["notebook_id"]),
            title=doc["title"],
            content=doc.get("content", ""),
            output_type=OutputType(doc["output_type"]),
            status=OutputStatus(doc["status"]),
            prompt=doc.get("prompt"),
            template_name=doc.get("template_name"),
            metadata=dict(doc.get("metadata") or {}),
            source_references=list(doc.get("source_references") or []),
            word_count=doc.get("word_count", 0),
            created_by=doc["created_by"],
            created_at=doc["created_at"],
            updated_at=doc["updated_at"],
            completed_at=doc.get("completed_at"),
        )

    def _reload(self, output_id: UUID) -> Result[Output]:
        doc = self._collection.find_one({"_id": str(output_id)})
        if doc is None:
            return Result.failure(f"Output with ID {output_id} not found")
        return Result.success(self._to_entity(doc))

    @staticmethod
    def _apply_common_filters(
        mongo_filter: Dict[str, Any],
        output_type: Optional[OutputType],
        status: Optional[OutputStatus],
    ) -> None:
        if output_type:
            mongo_filter["output_type"] = output_type.value
        if status:
            mongo_filter["status"] = status.value

    @staticmethod
    def _build_all_filter(query: Optional[ListAllOutputsQuery]) -> Dict[str, Any]:
        mongo_filter: Dict[str, Any] = {}
        if not query:
            return mongo_filter

        MongoOutputRepository._apply_common_filters(mongo_filter, query.output_type, query.status)

        if query.notebook_ids:
            mongo_filter["notebook_id"] = {"$in": [str(nid) for nid in query.notebook_ids]}

        date_filter: Dict[str, Any] = {}
        if query.created_after:
            date_filter["$gte"] = query.created_after
        if query.created_before:
            date_filter["$lte"] = query.created_before
        if date_filter:
            mongo_filter["created_at"] = date_filter

        return mongo_filter

    def _find(self, mongo_filter, sort_by, sort_order, offset, limit) -> List[Output]:
        sort_field = self._SORT_FIELDS.get(sort_by, "updated_at")
        direction = 1 if sort_order == SortOrder.ASC else -1
        cursor = self._collection.find(mongo_filter).sort([(sort_field, direction), ("_id", 1)])

        if offset and offset > 0:
            cursor = cursor.skip(offset)
        if limit:
            cursor = cursor.limit(limit)

        return [self._to_entity(doc) for doc in cursor]

    def add(self, output: Output) -> Result[Output]:
        try:
            if self._collection.count_documents({"_id": str(output.id)}, limit=1):
                return Result.failure(f"Output with ID {output.id} already exists")

            self._collection.insert_one(self._to_document(output))
            return Result.success(output)
        except PyMongoError as e:
            return Result.failure(f"Database error: {str(e)}")

    def update(self, output: Output) -> Result[Output]:
        try:
            document = self._to_document(output)
            document.pop("_id")
            document.pop("notebook_id")
            document.pop("created_at")
            document.pop("created_by")

            result = self._collection.update_one({"_id": str(output.id)}, {"$set": document})
            if result.matched_count == 0:
                return Result.failure(f"Output with ID {output.id} not found")

            return self._reload(output.id)
        except PyMongoError as e:
            return Result.failure(f"Database error: {str(e)}")

    def upsert(self, output: Output) -> Result[Output]:
        try:
            document = self._to_document(output)
            document.pop("_id")
            inserted_only = {
                key: document.pop(key) for key in ("notebook_id", "created_at", "created_by")
            }

            self._collection.update_one(
                {"_id": str(output.id)},
                {"$set": document, "$setOnInsert": inserted_only},
                upsert=True,
            )
            return self._reload(output.id)
        except PyMongoError as e:
            return Result.failure(f"Database error: {str(e)}")

    def get_by_id(self, output_id: UUID) -> Result[Optional[Output]]:
        try:
            doc = self._collection.find_one({"_id": str(output_id)})
            return Result.success(self._to_entity(doc) if doc else None)
        except PyMongoError as e:
            return Result.failure(f"Database error: {str(e)}")

    def exists(self, output_id: UUID) -> Result[bool]:
        try:
            return Result.success(
                self._collection.count_documents({"_id": str(output_id)}, limit=1) > 0
            )
        except PyMongoError as e:
            return Result.failure(f"Database error: {str(e)}")

    def delete(self, output_id: UUID) -> Result[None]:
        try:
            result = self._collection.delete_one({"_id": str(output_id)})
            if result.deleted_count == 0:
                return Result.failure(f"Output with ID {output_id} not found")

            return Result.success(None)
        except PyMongoError as e:
            return Result.failure(f"Database error: {str(e)}")

    def get_by_notebook(self, query: ListOutputsByNotebookQuery) -> Result[List[Output]]:
        try:
            mongo_filter: Dict[str, Any] = {"notebook_id": str(query.notebook_id)}
            self._apply_common_filters(mongo_filter, query.output_type, query.status)

            return Result.success(
                self._find(mongo_filter, query.sort_by, query.sort_order, query.offset, query.limit)
            )
        except PyMongoError as e:
            return Result.failure(f"Database error: {str(e)}")

    def get_all(self, query: Optional[ListAllOutputsQuery] = None) -> Result[List[Output]]:
        try:
            mongo_filter = self._build_all_filter(query)

            if query:
                outputs = self._find(
                    mongo_filter, query.sort_by, query.sort_order, query.offset, query.limit
                )
            else:
                outputs = self._find(mongo_filter, SortOption.UPDATED_AT, SortOrder.DESC, 0, None)

            return Result.success(outputs)
        except PyMongoError as e:
            return Result.failure(f"Database error: {str(e)}")

    def search(self, query: SearchOutputsQuery) -> Result[List[Output]]:
        try:
            pattern = {"$regex": re.escape(query.search_term), "$options": "i"}
            mongo_filter: Dict[str, Any] = {"$or": [{"title": pattern}, {"content": pattern}]}

            if query.notebook_id:
                mongo_filter["notebook_id"] = str(query.notebook_id)
            self._apply_common_filters(mongo_filter, query.output_type, query.status)

            return Result.success(
                self._find(mongo_filter, query.sort_by, query.sort_order, query.offset, query.limit)
            )
        except PyMongoError as e:
            return Result.failure(f"Database error: {str(e)}")

    def count_by_notebook(self, notebook_id: UUID) -> Result[int]:
        try:
            return Result.success(
                self._collection.count_documents({"notebook_id": str(notebook_id)})
            )
        except PyMongoError as e:
            return Result.failure(f"Database error: {str(e)}")

    def count(self, query: Optional[ListAllOutputsQuery] = None) -> Result[int]:
        try:
            return Result.success(self._collection.count_documents(self._build_all_filter(query)))
        except PyMongoError as e:
            return Result.failure(f"Database error: {str(e)}")

    def delete_by_notebook(self, notebook_id: UUID) -> Result[None]:
        try:
            self._collection.delete_many({"notebook_id": str(notebook_id)})
            return Result.success(None)
        except PyMongoError as e:
            return Result.failure(f"Database error: {str(e)}")
