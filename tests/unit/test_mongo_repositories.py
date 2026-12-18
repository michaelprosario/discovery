"""Unit tests for the MongoDB repositories (run against mongomock)."""
from datetime import datetime, timedelta
from uuid import uuid4

import pytest

from src.core.entities.notebook import Notebook
from src.core.entities.output import Output
from src.core.entities.refresh_token import RefreshToken
from src.core.entities.source import Source
from src.core.entities.user import User
from src.core.queries.notebook_queries import ListNotebooksQuery
from src.core.queries.output_queries import ListOutputsByNotebookQuery, SearchOutputsQuery
from src.core.queries.source_queries import ListSourcesQuery
from src.core.value_objects.enums import SortOption, SortOrder, SourceType, FileType
from src.infrastructure.database.mongo_connection import create_indexes
from src.infrastructure.repositories.mongo_notebook_repository import MongoNotebookRepository
from src.infrastructure.repositories.mongo_output_repository import MongoOutputRepository
from src.infrastructure.repositories.mongo_refresh_token_repository import MongoRefreshTokenRepository
from src.infrastructure.repositories.mongo_source_repository import MongoSourceRepository
from src.infrastructure.repositories.mongo_user_repository import MongoUserRepository

OWNER = "user@example.com"


@pytest.fixture
def notebooks(mongo_db):
    return MongoNotebookRepository(mongo_db)


@pytest.fixture
def sources(mongo_db):
    return MongoSourceRepository(mongo_db)


@pytest.fixture
def outputs(mongo_db):
    return MongoOutputRepository(mongo_db)


def make_notebook(name="Test Notebook", tags=None):
    return Notebook.create(name=name, created_by=OWNER, description="desc", tags=tags or []).value


def make_source(notebook_id, name="doc.txt", content_hash="h1"):
    return Source(
        notebook_id=notebook_id,
        name=name,
        source_type=SourceType.FILE,
        file_type=FileType.TXT,
        content_hash=content_hash,
        extracted_text="hello",
        metadata={"k": "v"},
        created_by=OWNER,
    )


def make_output(notebook_id, title="Post", content="body text"):
    output = Output.create(notebook_id=notebook_id, title=title, created_by=OWNER).value
    output.content = content
    return output


class TestMongoNotebookRepository:
    def test_add_and_get_roundtrip(self, notebooks):
        nb = make_notebook(tags=["z", "a"])
        assert notebooks.add(nb).is_success

        loaded = notebooks.get_by_id(nb.id).value
        assert loaded.id == nb.id
        assert loaded.name == "Test Notebook"
        assert loaded.tags == ["z", "a"]
        assert loaded.created_by == OWNER

    def test_add_duplicate_fails(self, notebooks):
        nb = make_notebook()
        notebooks.add(nb)
        result = notebooks.add(nb)
        assert result.is_failure and "already exists" in result.error

    def test_get_missing_returns_none(self, notebooks):
        result = notebooks.get_by_id(uuid4())
        assert result.is_success and result.value is None

    def test_exists_by_name_is_case_insensitive_and_honors_exclude(self, notebooks):
        nb = make_notebook()
        notebooks.add(nb)
        assert notebooks.exists_by_name("TEST notebook").value is True
        assert notebooks.exists_by_name("Test Notebook", exclude_id=nb.id).value is False
        assert notebooks.exists_by_name("Other").value is False

    def test_update_changes_fields_and_fails_for_missing(self, notebooks):
        nb = make_notebook()
        assert notebooks.update(nb).is_failure

        notebooks.add(nb)
        nb.name = "Renamed"
        result = notebooks.update(nb)
        assert result.is_success and result.value.name == "Renamed"
        assert notebooks.exists_by_name("renamed").value is True
        assert notebooks.exists_by_name("test notebook").value is False

    def test_upsert_inserts_then_updates(self, notebooks):
        nb = make_notebook()
        assert notebooks.upsert(nb).is_success
        nb.name = "Again"
        assert notebooks.upsert(nb).value.name == "Again"
        assert notebooks.count().value == 1

    def test_get_all_tag_filter_sort_and_pagination(self, notebooks):
        for name, tags in [("B", ["python"]), ("A", ["java"]), ("C", ["python", "ml"])]:
            notebooks.add(make_notebook(name, tags))

        by_tag = notebooks.get_all(ListNotebooksQuery(tags=["python"])).value
        assert sorted(n.name for n in by_tag) == ["B", "C"]
        assert notebooks.count(ListNotebooksQuery(tags=["python"])).value == 2

        ordered = notebooks.get_all(
            ListNotebooksQuery(sort_by=SortOption.NAME, sort_order=SortOrder.ASC)
        ).value
        assert [n.name for n in ordered] == ["A", "B", "C"]

        page = notebooks.get_all(
            ListNotebooksQuery(sort_by=SortOption.NAME, sort_order=SortOrder.ASC, limit=1, offset=1)
        ).value
        assert [n.name for n in page] == ["B"]

    def test_delete_cascades_to_sources_and_outputs(self, notebooks, sources, outputs):
        nb = make_notebook()
        other = make_notebook("Other")
        notebooks.add(nb)
        notebooks.add(other)
        sources.add(make_source(nb.id))
        sources.add(make_source(other.id, content_hash="h2"))
        outputs.add(make_output(nb.id))

        assert notebooks.delete(nb.id).is_success

        assert sources.count(nb.id, include_deleted=True).value == 0
        assert outputs.count_by_notebook(nb.id).value == 0
        assert sources.count(other.id).value == 1

    def test_delete_missing_fails(self, notebooks):
        assert notebooks.delete(uuid4()).is_failure


class TestMongoSourceRepository:
    def test_roundtrip_preserves_enums_and_metadata(self, sources):
        src = make_source(uuid4())
        sources.add(src)
        loaded = sources.get_by_id(src.id).value
        assert loaded.source_type == SourceType.FILE
        assert loaded.file_type == FileType.TXT
        assert loaded.metadata == {"k": "v"}

    def test_soft_delete_hides_source_unless_included(self, sources):
        nb_id = uuid4()
        src = make_source(nb_id)
        sources.add(src)

        assert sources.soft_delete(src.id).is_success
        assert sources.get_by_id(src.id).value is None
        assert sources.get_by_id(src.id, include_deleted=True).value is not None
        assert sources.count(nb_id).value == 0
        assert sources.count(nb_id, include_deleted=True).value == 1
        assert sources.soft_delete(src.id).is_failure  # already deleted
        assert sources.soft_delete(uuid4()).is_failure  # missing

    def test_get_by_content_hash_ignores_deleted_and_other_notebooks(self, sources):
        nb_id = uuid4()
        src = make_source(nb_id, content_hash="abc")
        sources.add(src)

        assert sources.get_by_content_hash(nb_id, "abc").value.id == src.id
        assert sources.get_by_content_hash(uuid4(), "abc").value is None
        sources.soft_delete(src.id)
        assert sources.get_by_content_hash(nb_id, "abc").value is None

    def test_get_by_notebook_filters_and_sorts(self, sources):
        nb_id = uuid4()
        sources.add(make_source(nb_id, "b.txt", "1"))
        sources.add(make_source(nb_id, "a.txt", "2"))

        result = sources.get_by_notebook(
            nb_id,
            ListSourcesQuery(notebook_id=nb_id, sort_by=SortOption.NAME, sort_order=SortOrder.ASC),
        ).value
        assert [s.name for s in result] == ["a.txt", "b.txt"]

        none = sources.get_by_notebook(
            nb_id, ListSourcesQuery(notebook_id=nb_id, source_types=[SourceType.URL])
        ).value
        assert none == []

    def test_update_and_hard_delete(self, sources):
        src = make_source(uuid4())
        assert sources.update(src).is_failure
        sources.add(src)
        src.name = "new.txt"
        assert sources.update(src).value.name == "new.txt"
        assert sources.delete(src.id).is_success
        assert sources.delete(src.id).is_failure


class TestMongoOutputRepository:
    def test_roundtrip_and_update(self, outputs):
        out = make_output(uuid4())
        outputs.add(out)
        out.title = "Changed"
        assert outputs.update(out).value.title == "Changed"
        assert outputs.get_by_id(out.id).value.title == "Changed"

    def test_search_is_case_insensitive_and_escapes_regex(self, outputs):
        nb_id = uuid4()
        outputs.add(make_output(nb_id, "Alpha", "Contains (special) chars"))
        outputs.add(make_output(nb_id, "Beta", "plain"))

        hit = outputs.search(SearchOutputsQuery(search_term="(SPECIAL)")).value
        assert [o.title for o in hit] == ["Alpha"]
        assert outputs.search(SearchOutputsQuery(search_term="beta")).value[0].title == "Beta"

    def test_get_by_notebook_count_and_delete_by_notebook(self, outputs):
        nb_id = uuid4()
        outputs.add(make_output(nb_id, "One"))
        outputs.add(make_output(nb_id, "Two"))
        outputs.add(make_output(uuid4(), "Elsewhere"))

        listed = outputs.get_by_notebook(ListOutputsByNotebookQuery(notebook_id=nb_id)).value
        assert len(listed) == 2
        assert outputs.count_by_notebook(nb_id).value == 2
        assert outputs.count().value == 3

        outputs.delete_by_notebook(nb_id)
        assert outputs.count().value == 1


class TestMongoUserAndTokenRepositories:
    def test_user_unique_email_enforced_by_index(self, mongo_db):
        create_indexes(mongo_db)
        users = MongoUserRepository(mongo_db)
        user = User(email="a@example.com", password_hash="x")
        assert users.add(user).is_success

        duplicate = users.add(User(email="a@example.com", password_hash="y"))
        assert duplicate.is_failure and "already exists" in duplicate.error

    def test_user_lookup_normalizes_email(self, mongo_db):
        users = MongoUserRepository(mongo_db)
        user = User(email="a@example.com", password_hash="x", display_name="A")
        users.add(user)

        assert users.get_by_email("  A@Example.com ").value.id == user.id
        assert users.exists_by_email("A@EXAMPLE.COM").value is True
        assert users.get_by_id(user.id).value.display_name == "A"

    def test_user_update(self, mongo_db):
        users = MongoUserRepository(mongo_db)
        user = User(email="a@example.com", password_hash="x")
        assert users.update(user).is_failure
        users.add(user)
        user.display_name = "New"
        assert users.update(user).value.display_name == "New"

    def test_refresh_token_lifecycle(self, mongo_db):
        tokens = MongoRefreshTokenRepository(mongo_db)
        user_id = uuid4()
        token = RefreshToken(
            user_id=user_id, token_hash="hash1", expires_at=datetime.utcnow() + timedelta(days=1)
        )
        tokens.add(token)

        loaded = tokens.get_by_hash("hash1").value
        assert loaded.id == token.id and loaded.is_active

        successor = uuid4()
        token.revoke(replaced_by=successor)
        updated = tokens.update(token).value
        assert updated.is_revoked and updated.replaced_by == successor

    def test_revoke_all_for_user_only_touches_that_user(self, mongo_db):
        tokens = MongoRefreshTokenRepository(mongo_db)
        mine, theirs = uuid4(), uuid4()
        expires = datetime.utcnow() + timedelta(days=1)
        tokens.add(RefreshToken(user_id=mine, token_hash="m", expires_at=expires))
        tokens.add(RefreshToken(user_id=theirs, token_hash="t", expires_at=expires))

        tokens.revoke_all_for_user(mine)

        assert tokens.get_by_hash("m").value.is_revoked
        assert not tokens.get_by_hash("t").value.is_revoked
