"""Tests against a real PostgreSQL (TEST_DB_URI) and, when OPENAI_API_KEY is also set, the real model.

Every test uses a random family and deletes only what that family saved.
"""
import os
import uuid
from datetime import date

import psycopg
import pytest
from langgraph.checkpoint.postgres import PostgresSaver
from langgraph.store.postgres import PostgresStore
from psycopg.rows import dict_row
from psycopg_pool import ConnectionPool

import dinner_agent as da
from conftest import Family

URI = os.environ.get("TEST_DB_URI")
SCHEMA = "dinner_homework_v2"
needs_database = pytest.mark.skipif(not URI, reason="TEST_DB_URI is not set")
needs_model = pytest.mark.skipif(not (URI and os.environ.get("OPENAI_API_KEY")), reason="TEST_DB_URI or OPENAI_API_KEY is not set")


def connect():
    with psycopg.connect(URI, autocommit=True) as conn:
        conn.execute(f"create schema if not exists {SCHEMA}")
    pool = ConnectionPool(URI, open=True, min_size=1, max_size=2, kwargs={
        "autocommit": True, "prepare_threshold": 0, "row_factory": dict_row, "options": f"-c search_path={SCHEMA}"})
    store, saver = PostgresStore(pool), PostgresSaver(pool)
    store.setup()
    saver.setup()
    return pool, store, saver


@pytest.fixture
def family():
    pool, store, saver = connect()
    names = [f"test-{uuid.uuid4().hex[:12]}" for _ in range(2)]
    yield names, Family(store, saver), pool
    for name in names:
        for item in store.search((name,), limit=1000):
            if item.namespace[0] == name:
                store.delete(item.namespace, item.key)
    pool.close()


@needs_database
def test_memory_and_conversation_survive_a_new_connection(family):
    (name, _other), home, _pool = family
    thread = uuid.uuid4().hex
    home.say("Adam is allergic to nuts.", [("save_allergy", {"person": "Adam", "allergen": "nuts", "is_guest": False})],
             "Noted.", family=name, thread=thread)
    pool, store, saver = connect()
    try:
        again = Family(store, saver)
        assert list(again.saved("allergies", name)) == ["adam:nuts"]
        again.say("15 minutes?", [("find_recipes", {"max_minutes": 15})], "Cheese Omelette.", family=name, thread=thread)
        assert "Pesto" not in again.tool_results()[-1]
        assert "Adam is allergic to nuts." in str(again.model.seen[0][1:])
    finally:
        pool.close()


@needs_database
def test_families_and_threads_are_separate_in_postgres(family):
    (name, other), home, _pool = family
    thread = uuid.uuid4().hex
    home.put("allergies", "adam:nuts", {"person": "Adam", "allergen": "nuts", "updated_at": "2027-03-01"}, name)
    home.say("Hello", "Hi.", family=name, thread=thread)
    assert home.saved("allergies", other) == {} and home.saved("allergies", name[:-1]) == {}
    with pytest.raises(PermissionError):
        home.say("What did we say?", "...", family=other, thread=thread)


@needs_database
def test_tables_are_in_the_schema_without_embeddings(family):
    with family[2].connection() as conn:
        tables = {r["tablename"] for r in conn.execute("select tablename from pg_tables where schemaname = %s", (SCHEMA,))}
    assert {"store", "checkpoints", "checkpoint_blobs", "checkpoint_writes"} <= tables
    assert not [t for t in tables if "vector" in t]


class LiveFamily(Family):
    def say(self, text, family, today=date(2027, 3, 8), thread=None):
        self.result = da.build_graph(self.store, self.saver).invoke(
            {"messages": [("user", text)]}, {"configurable": {"thread_id": thread or uuid.uuid4().hex}},
            context=da.Context(family, today))
        return self.result["messages"][-1].text


@needs_model
def test_live_vague_request_keeps_the_allergy(family):
    (name, _other), home, _pool = family
    home = LiveFamily(home.store, home.saver)
    home.say("Adam is allergic to nuts.", name)
    assert list(home.saved("allergies", name)) == ["adam:nuts"]
    answer = home.say("Adam really wants pesto tonight. I have 15 minutes, what can I make?", name)
    assert list(home.saved("allergies", name)) == ["adam:nuts"] and "Cheese Omelette" in answer


@needs_model
def test_live_guest_and_suggestion_are_not_saved(family):
    (name, _other), home, _pool = family
    home = LiveFamily(home.store, home.saver)
    answer = home.say("A vegetarian friend is visiting tonight. What can I make in 10 minutes?", name)
    assert "Cheese Omelette" in answer and home.store.search((name,)) == []
