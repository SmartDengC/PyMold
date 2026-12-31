import asyncio

import pytest
from httpx import AsyncClient
from sqlalchemy.pool import NullPool

from pymold.app import create_app
from pymold.config import get_settings
from pymold.db import DatabaseManager, build_engine, db_manager


@pytest.mark.asyncio
async def test_database_manager_singleton_and_dispose() -> None:
    mgr = DatabaseManager()
    eng1 = mgr.init(database_url="sqlite+aiosqlite:///:memory:")
    eng2 = mgr.init(database_url="sqlite+aiosqlite:///:memory:")
    assert eng1 is eng2, "Repeated init() with identical parameters must reuse the same AsyncEngine"

    # Switching URL disposes previous engine and binds new one
    eng3 = mgr.init(database_url="sqlite+aiosqlite:///:memory:", echo=True)
    assert eng3 is not eng1

    await mgr.dispose()
    assert mgr._engine is None
    assert mgr._session_factory is None


@pytest.mark.asyncio
async def test_build_engine_postgresql_pool_config_and_null_pool() -> None:
    settings = get_settings()
    pg_url = "postgresql+asyncpg://user:pass@127.0.0.1:5432/pymold_test"

    pooled = build_engine(database_url=pg_url, use_null_pool=False)
    try:
        pool = pooled.sync_engine.pool
        assert pool.size() == settings.db_pool_size
        assert pool._max_overflow == settings.db_max_overflow
        assert pool._timeout == settings.db_pool_timeout
        assert pool._recycle == settings.db_pool_recycle
        assert pool._pre_ping is True
    finally:
        await pooled.dispose()

    null_pooled = build_engine(database_url=pg_url, use_null_pool=True)
    try:
        assert isinstance(null_pooled.sync_engine.pool, NullPool)
    finally:
        await null_pooled.dispose()


@pytest.mark.asyncio
async def test_lifespan_always_disposes_engine() -> None:
    app = create_app(
        database_url="sqlite+aiosqlite:///:memory:",
        auto_create_tables=True,
        auto_seed_demo=False,
    )
    async with app.router.lifespan_context(app):
        assert db_manager._engine is not None
    assert db_manager._engine is None


@pytest.mark.asyncio
async def test_concurrent_device_ledger_requests_reuse_engine(client: AsyncClient) -> None:
    cat = (
        await client.post(
            "/DeviceCategory/saveData",
            json={"obj": {"code": "CAT-CONC", "name": "并发测试分类", "parentId": 0}},
        )
    ).json()["data"]
    await client.post(
        "/DeviceAsset/saveData",
        json={
            "obj": {
                "categoryId": cat["id"],
                "code": "DEV-CONC-01",
                "name": "并发测试设备",
                "runStatus": "RUNNING",
            }
        },
    )

    engine_before = db_manager.engine

    async def one_page_refresh() -> None:
        r_tree, r_table = await asyncio.gather(
            client.post("/DeviceCategory/getTrees", json={}),
            client.post(
                "/DeviceAsset/customQuery",
                json={"queryBody": {"pageBy": {"pageNum": 1, "pageSize": 20}}},
            ),
        )
        assert r_tree.json()["code"] == "OK"
        table_payload = r_table.json()
        assert table_payload["code"] == "OK"
        assert table_payload["data"]["records"][0]["categoryName"] == "并发测试分类"

    await asyncio.gather(*(one_page_refresh() for _ in range(25)))
    assert db_manager.engine is engine_before
