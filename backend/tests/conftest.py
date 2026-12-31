from collections.abc import AsyncGenerator

import pytest
import pytest_asyncio
from httpx import ASGITransport, AsyncClient

from pymold.app import create_app
from pymold.core.model import Base
from pymold.db import db_manager


@pytest_asyncio.fixture
async def client() -> AsyncGenerator[AsyncClient, None]:
    app = create_app(
        database_url="sqlite+aiosqlite:///:memory:",
        auto_create_tables=True,
        auto_seed_demo=False,
    )
    db_manager.init(database_url="sqlite+aiosqlite:///:memory:")
    async with db_manager.engine.begin() as conn:
        await conn.run_sync(Base.metadata.create_all)

    transport = ASGITransport(app=app)
    async with AsyncClient(transport=transport, base_url="http://testserver") as ac:
        yield ac

    await db_manager.dispose()
