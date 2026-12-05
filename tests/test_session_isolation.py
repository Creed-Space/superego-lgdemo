import asyncio
from typing import cast

import aiosqlite
import pytest
from fastapi import HTTPException
from langgraph.checkpoint.base import BaseCheckpointSaver
from langgraph.checkpoint.sqlite.aio import AsyncSqliteSaver
from langchain_core.messages import HumanMessage

from api_routers import api_key, runs, threads
from backend_models import (
    CheckpointConfigurable,
    RunConfig,
    StreamRunInput,
    StreamRunRequest,
    checkpoint_thread_id,
)
from keystore import keystore
from superego_core_async import create_workflow


SESSION_A = "a" * 64
SESSION_B = "b" * 64
THREAD_ID = "12345678-1234-4234-8234-123456789abc"


@pytest.fixture(autouse=True)
def clear_session_state():
    keystore.clear()
    api_key.checkpointer_instance = None
    runs.checkpointer_instance = None
    threads.checkpointer_instance = None
    yield
    keystore.clear()


def test_runtime_generation_prevents_stale_key_overwrite():
    first_generation, changed = keystore.set_key(SESSION_A, "first-key")
    assert changed is True

    second_generation, changed = keystore.set_key(SESSION_A, "second-key")
    assert changed is True
    assert second_generation > first_generation

    assert not keystore.set_runtime(
        SESSION_A,
        first_generation,
        "stale-graph",
        "stale-inner-graph",
    )
    assert keystore.set_runtime(
        SESSION_A,
        second_generation,
        "current-graph",
        "current-inner-graph",
    )
    assert keystore.get_runtime(SESSION_A).graph_app == "current-graph"


def test_api_key_contract_uses_secret_field_and_header_session():
    request = api_key.ApiKeyRequest(api_key="never-log-this-key")
    assert "never-log-this-key" not in repr(request)
    assert set(request.model_dump()) == {"api_key"}

    header = next(
        parameter
        for route in api_key.router.routes
        if route.path == "/api/key/set"
        for parameter in route.dependant.header_params
    )
    assert header.alias == "X-Session-ID"
    assert header.required is True


@pytest.mark.asyncio
async def test_clear_api_key_removes_only_calling_session_runtime():
    generation_a, _ = keystore.set_key(SESSION_A, "key-a")
    generation_b, _ = keystore.set_key(SESSION_B, "key-b")
    keystore.set_runtime(SESSION_A, generation_a, "graph-a", "inner-a")
    keystore.set_runtime(SESSION_B, generation_b, "graph-b", "inner-b")

    response = await api_key.clear_api_key(x_session_id=SESSION_A)

    assert response.status_code == 204
    assert keystore.get_key(SESSION_A) is None
    assert keystore.get_runtime(SESSION_A) is None
    assert keystore.get_key(SESSION_B) == "key-b"
    assert keystore.get_runtime(SESSION_B).graph_app == "graph-b"


@pytest.mark.asyncio
async def test_workflow_compilation_reuses_supplied_checkpointer():
    shared_checkpointer = cast(BaseCheckpointSaver, object())

    graph, returned_checkpointer, inner_graph = await create_workflow(
        superego_model=None,
        inner_model=None,
        checkpointer=shared_checkpointer,
    )

    assert graph is None
    assert inner_graph is None
    assert returned_checkpointer is shared_checkpointer


@pytest.mark.asyncio
async def test_concurrent_api_key_initialization_keeps_workflows_per_session(
    monkeypatch,
):
    shared_checkpointer = object()
    api_key.checkpointer_instance = shared_checkpointer

    def fake_create_models(key):
        return f"superego:{key}", f"inner:{key}"

    async def fake_create_workflow(superego_model, inner_model, checkpointer):
        await asyncio.sleep(0)
        return (
            f"graph:{superego_model}",
            checkpointer,
            f"graph:{inner_model}",
        )

    monkeypatch.setattr("superego_core_async.create_models", fake_create_models)
    monkeypatch.setattr("superego_core_async.create_workflow", fake_create_workflow)

    responses = await asyncio.gather(
        api_key.set_api_key(
            api_key.ApiKeyRequest(api_key="key-a"),
            x_session_id=SESSION_A,
        ),
        api_key.set_api_key(
            api_key.ApiKeyRequest(api_key="key-b"),
            x_session_id=SESSION_B,
        ),
    )

    assert [response["status"] for response in responses] == ["success", "success"]
    assert keystore.get_runtime(SESSION_A).graph_app == "graph:superego:key-a"
    assert keystore.get_runtime(SESSION_B).graph_app == "graph:superego:key-b"
    assert not hasattr(runs.router, "graph_app_instance")
    assert not hasattr(threads.router, "graph_app_instance")


@pytest.mark.asyncio
async def test_run_uses_calling_sessions_graph_and_checkpoint_namespace(monkeypatch):
    shared_checkpointer = object()
    runs.checkpointer_instance = shared_checkpointer
    generation_a, _ = keystore.set_key(SESSION_A, "key-a")
    generation_b, _ = keystore.set_key(SESSION_B, "key-b")
    keystore.set_runtime(SESSION_A, generation_a, "graph-a", "inner-a")
    keystore.set_runtime(SESSION_B, generation_b, "graph-b", "inner-b")

    captured = []

    def fake_stream_events(**kwargs):
        captured.append(kwargs)

        async def empty_stream():
            if False:
                yield None

        return empty_stream()

    monkeypatch.setattr(runs, "stream_events", fake_stream_events)
    request = StreamRunRequest(
        input=StreamRunInput(type="human", content="hello"),
        configurable=CheckpointConfigurable(
            thread_id=THREAD_ID,
            runConfig=RunConfig(configuredModules=[]),
        ),
    )

    await runs.run_stream_endpoint(request, x_session_id=SESSION_A)
    await runs.run_stream_endpoint(request, x_session_id=SESSION_B)

    assert captured[0]["run_app"] == "graph-a"
    assert captured[1]["run_app"] == "graph-b"
    assert captured[0]["internal_thread_id"] == checkpoint_thread_id(
        SESSION_A, THREAD_ID
    )
    assert captured[1]["internal_thread_id"] == checkpoint_thread_id(
        SESSION_B, THREAD_ID
    )
    assert captured[0]["internal_thread_id"] != captured[1]["internal_thread_id"]
    assert SESSION_A not in captured[0]["internal_thread_id"]
    assert SESSION_B not in captured[1]["internal_thread_id"]


@pytest.mark.asyncio
async def test_stream_writes_only_to_internal_checkpoint_thread_id():
    class FakeRunApp:
        config = None

        def astream_events(self, _input, config, version):
            assert version == "v1"
            self.config = config

            async def no_events():
                if False:
                    yield None

            return no_events()

    run_app = FakeRunApp()
    configurable = CheckpointConfigurable(
        thread_id=THREAD_ID,
        runConfig=RunConfig(configuredModules=[]),
    )
    internal_thread_id = checkpoint_thread_id(SESSION_A, THREAD_ID)

    events = [
        event
        async for event in runs.stream_events(
            thread_id=THREAD_ID,
            input_messages=[HumanMessage(content="hello")],
            run_config=configurable.runConfig,
            configurable_metadata=configurable,
            internal_thread_id=internal_thread_id,
            run_app=run_app,
            checkpointer=cast(BaseCheckpointSaver, object()),
        )
    ]

    assert len(events) == 2
    assert run_app.config["configurable"]["thread_id"] == internal_thread_id


@pytest.mark.asyncio
async def test_history_lookup_cannot_cross_session_namespace():
    class FakeGraph:
        def __init__(self):
            self.configs = []

        async def aget_state(self, config):
            self.configs.append(config)
            return None

    class FakeCheckpointer:
        async def aget_tuple(self, _config):
            return None

    graph_a = FakeGraph()
    graph_b = FakeGraph()
    generation_a, _ = keystore.set_key(SESSION_A, "key-a")
    generation_b, _ = keystore.set_key(SESSION_B, "key-b")
    keystore.set_runtime(SESSION_A, generation_a, graph_a, "inner-a")
    keystore.set_runtime(SESSION_B, generation_b, graph_b, "inner-b")
    threads.checkpointer_instance = FakeCheckpointer()

    with pytest.raises(HTTPException) as error_a:
        await threads.get_thread_latest_endpoint(
            x_session_id=SESSION_A,
            thread_id=THREAD_ID,
        )
    with pytest.raises(HTTPException) as error_b:
        await threads.get_thread_latest_endpoint(
            x_session_id=SESSION_B,
            thread_id=THREAD_ID,
        )

    assert error_a.value.status_code == 404
    assert error_b.value.status_code == 404
    assert graph_a.configs[0]["configurable"]["thread_id"] == checkpoint_thread_id(
        SESSION_A, THREAD_ID
    )
    assert graph_b.configs[0]["configurable"]["thread_id"] == checkpoint_thread_id(
        SESSION_B, THREAD_ID
    )


@pytest.mark.asyncio
async def test_delete_removes_only_calling_session_checkpoints_and_writes():
    connection = await aiosqlite.connect(":memory:")
    checkpointer = AsyncSqliteSaver(connection)
    await checkpointer.setup()
    threads.checkpointer_instance = checkpointer

    internal_a = checkpoint_thread_id(SESSION_A, THREAD_ID)
    internal_b = checkpoint_thread_id(SESSION_B, THREAD_ID)
    try:
        await connection.executemany(
            """
            INSERT INTO checkpoints
                (thread_id, checkpoint_ns, checkpoint_id, type, checkpoint, metadata)
            VALUES (?, '', 'checkpoint', 'json', ?, ?)
            """,
            [(internal_a, b"{}", b"{}"), (internal_b, b"{}", b"{}")],
        )
        await connection.executemany(
            """
            INSERT INTO writes
                (thread_id, checkpoint_ns, checkpoint_id, task_id, idx, channel, type, value)
            VALUES (?, '', 'checkpoint', 'task', 0, 'messages', 'json', ?)
            """,
            [(internal_a, b"{}"), (internal_b, b"{}")],
        )
        await connection.commit()

        response = await threads.delete_thread_endpoint(
            x_session_id=SESSION_A,
            thread_id=THREAD_ID,
        )

        assert response.status_code == 204
        for table in ("checkpoints", "writes"):
            async with connection.execute(
                f"SELECT thread_id FROM {table} ORDER BY thread_id"
            ) as cursor:
                rows = await cursor.fetchall()
            assert rows == [(internal_b,)]
    finally:
        await connection.close()
