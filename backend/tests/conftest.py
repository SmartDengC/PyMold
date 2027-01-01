from collections.abc import AsyncGenerator
from pathlib import Path
import sys

import pytest_asyncio
from fastapi import FastAPI
from httpx import ASGITransport, AsyncClient

from pymold.app import attach_pymold
from pymold.cli.generator import generate_module
from pymold.core.model import Base
from pymold.db import db_manager

REPO_ROOT = Path(__file__).resolve().parents[2]
SCHEMAS_DIR = REPO_ROOT / "schemas"


@pytest_asyncio.fixture
async def client(tmp_path: Path) -> AsyncGenerator[AsyncClient, None]:
    # Generate modules into an isolated host package directory to verify
    # zero coupling to built-in demo modules.
    pkg_name = f"host_app_modules_{abs(hash(str(tmp_path))) % 1_000_000}"
    for schema_name in ("material_dict.yaml", "device_ledger.yaml", "process_route.yaml"):
        generate_module(
            SCHEMAS_DIR / schema_name,
            backend_root=tmp_path,
            generate_backend=True,
            generate_frontend=False,
            package_prefix=pkg_name,
        )

    modules_dir = tmp_path / pkg_name
    (modules_dir / "__init__.py").write_text("", encoding="utf-8")

    sys.path.insert(0, str(tmp_path))
    try:
        app = FastAPI(title="HostApp")
        mounted = attach_pymold(
            app,
            modules_dir=modules_dir,
            package_prefix=pkg_name,
        )
        assert "/MaterialDict" in mounted
        assert "/DeviceCategory" in mounted
        assert "/DeviceAsset" in mounted
        assert "/ProcessRoute" in mounted
        assert "/ProcessStep" in mounted

        @app.get("/health")
        async def health():
            return {"code": "OK", "message": "ok", "data": {"modules": mounted}}

        db_manager.init(database_url="sqlite+aiosqlite:///:memory:")
        async with db_manager.engine.begin() as conn:
            await conn.run_sync(Base.metadata.create_all)

        transport = ASGITransport(app=app)
        async with AsyncClient(transport=transport, base_url="http://testserver") as ac:
            yield ac
    finally:
        await db_manager.dispose()
        if str(tmp_path) in sys.path:
            sys.path.remove(str(tmp_path))
        for mod_key in [k for k in sys.modules if k == pkg_name or k.startswith(f"{pkg_name}.")]:
            sys.modules.pop(mod_key, None)
        # Clean up generated metadata tables so isolated pytest runs never collide
        for tbl_name in [
            "t_material_dict",
            "t_device_asset",
            "t_device_category",
            "t_process_step",
            "t_process_route",
        ]:
            if tbl_name in Base.metadata.tables:
                Base.metadata.remove(Base.metadata.tables[tbl_name])
