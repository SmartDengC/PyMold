from collections.abc import Callable
import importlib
import json
import pkgutil
from contextlib import asynccontextmanager
from pathlib import Path
from typing import Any
from urllib.parse import unquote

from fastapi import APIRouter, FastAPI
from fastapi.middleware.cors import CORSMiddleware
from starlette.types import ASGIApp, Message, Receive, Scope, Send

from pymold.config import get_settings
from pymold.context import CommData, parse_comm_data, reset_comm_data, set_comm_data
from pymold.core.controller import BaseController
from pymold.core.exceptions import register_exception_handlers
from pymold.core.model import Base
from pymold.db import db_manager, get_db_session


class CommDataMiddleware:
    """Pure ASGI middleware extracting CommData from headers or JSON body into ContextVar."""

    def __init__(self, app: ASGIApp) -> None:
        self.app = app

    async def __call__(self, scope: Scope, receive: Receive, send: Send) -> None:
        if scope["type"] != "http":
            await self.app(scope, receive, send)
            return

        headers = {k.decode("latin-1").lower(): v.decode("latin-1") for k, v in scope.get("headers", [])}
        comm_data = self._from_headers(headers)

        content_type = headers.get("content-type", "")
        if comm_data is None and "application/json" in content_type.lower():
            body_chunks: list[bytes] = []
            more_body = True
            while more_body:
                message = await receive()
                if message["type"] == "http.request":
                    body_chunks.append(message.get("body", b""))
                    more_body = message.get("more_body", False)
                else:
                    break
            full_body = b"".join(body_chunks)

            try:
                parsed = json.loads(full_body.decode("utf-8")) if full_body else None
                if isinstance(parsed, dict) and ("commData" in parsed or "comm_data" in parsed):
                    comm_data = parse_comm_data(parsed.get("commData") or parsed.get("comm_data"))
            except Exception:
                pass

            sent = False

            async def replay_receive() -> Message:
                nonlocal sent
                if not sent:
                    sent = True
                    return {"type": "http.request", "body": full_body, "more_body": False}
                return {"type": "http.disconnect"}

            token = set_comm_data(comm_data or parse_comm_data(None))
            try:
                await self.app(scope, replay_receive, send)
            finally:
                reset_comm_data(token)
            return

        token = set_comm_data(comm_data or parse_comm_data(None))
        try:
            await self.app(scope, receive, send)
        finally:
            reset_comm_data(token)

    @staticmethod
    def _from_headers(headers: dict[str, str]) -> CommData | None:
        raw_comm = headers.get("x-comm-data")
        if raw_comm:
            decoded = unquote(raw_comm)
            try:
                parsed = json.loads(decoded)
                return parse_comm_data(parsed)
            except Exception:
                return parse_comm_data(decoded)

        user_code = headers.get("x-user-code")
        user_name = headers.get("x-user-name")
        if user_code or user_name:
            return CommData(
                user_code=unquote(user_code or "admin"),
                user_name=unquote(user_name or user_code or "管理员"),
            )
        return None


def discover_and_register_modules(
    app: FastAPI,
    modules_dir: Path | str | None = None,
    package_prefix: str = "pymold.modules",
) -> list[str]:
    """Auto-discover module packages, import ORM models, and mount routers.

    Args:
        app: Target FastAPI application.
        modules_dir: Filesystem directory containing module sub-packages.
            Defaults to this package's ``modules`` directory.
        package_prefix: Dotted Python package prefix corresponding to ``modules_dir``
            (e.g. ``"app.modules"`` when integrating into a host project).
    """
    registered: list[str] = []
    target_dir = Path(modules_dir) if modules_dir is not None else (Path(__file__).resolve().parent / "modules")
    if not target_dir.exists():
        return registered

    for module_info in sorted(pkgutil.iter_modules([str(target_dir)]), key=lambda m: m.name):
        if module_info.name.startswith("_"):
            continue
        pkg_name = f"{package_prefix}.{module_info.name}"

        # Ensure ORM models are imported so SQLAlchemy metadata & Alembic discover them
        for sub in ("model", "controller"):
            sub_mod_name = f"{pkg_name}.{sub}"
            try:
                mod = importlib.import_module(sub_mod_name)
            except ModuleNotFoundError as exc:
                if exc.name == sub_mod_name:
                    continue
                raise

            if sub == "controller":
                routers: list[APIRouter] = []
                if hasattr(mod, "routers") and isinstance(mod.routers, (list, tuple)):
                    routers.extend(mod.routers)
                elif hasattr(mod, "router") and isinstance(mod.router, APIRouter):
                    routers.append(mod.router)
                elif hasattr(mod, "controller") and isinstance(mod.controller, BaseController):
                    routers.append(mod.controller.router)

                for router in routers:
                    app.include_router(router)
                    registered.append(router.prefix)

    return registered


def attach_pymold(
    app: FastAPI,
    *,
    db_session_override: Callable[..., Any] | None = None,
    modules_dir: Path | str | None = None,
    package_prefix: str = "pymold.modules",
) -> list[str]:
    """Attach PyMold middleware, exception handlers, optional DB override, and module routers to a host FastAPI app."""
    app.add_middleware(CommDataMiddleware)
    register_exception_handlers(app)
    if db_session_override is not None:
        app.dependency_overrides[get_db_session] = db_session_override
    if modules_dir is not None:
        return discover_and_register_modules(app, modules_dir=modules_dir, package_prefix=package_prefix)
    return []


def create_app(
    database_url: str | None = None,
    auto_create_tables: bool | None = None,
    auto_seed_demo: bool | None = None,
    modules_dir: Path | str | None = None,
    package_prefix: str = "pymold.modules",
) -> FastAPI:
    settings = get_settings()
    should_create = settings.auto_create_tables if auto_create_tables is None else auto_create_tables
    _ = auto_seed_demo  # Kept for signature backward compatibility; package branch ships without demo seed data.

    @asynccontextmanager
    async def lifespan(_app: FastAPI):
        db_manager.init(database_url=database_url)
        try:
            if should_create:
                async with db_manager.engine.begin() as conn:
                    await conn.run_sync(Base.metadata.create_all)
            yield
        finally:
            await db_manager.dispose()

    app = FastAPI(
        title=f"{settings.app_name} API",
        version="0.1.0",
        description="PyMold standard table-driven FastAPI + PostgreSQL backend",
        lifespan=lifespan,
    )

    app.add_middleware(
        CORSMiddleware,
        allow_origins=settings.cors_origin_list or ["*"],
        allow_credentials=True,
        allow_methods=["*"],
        allow_headers=["*"],
    )
    app.add_middleware(CommDataMiddleware)
    register_exception_handlers(app)

    mounted = discover_and_register_modules(app, modules_dir=modules_dir, package_prefix=package_prefix)

    @app.get("/health", tags=["System"])
    async def health() -> dict[str, Any]:
        return {
            "code": "OK",
            "message": "服务运行正常",
            "data": {"status": "healthy", "modules": mounted},
        }

    return app


app = create_app()
