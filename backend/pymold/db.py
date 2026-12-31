from collections.abc import AsyncGenerator

from sqlalchemy.ext.asyncio import (
    AsyncEngine,
    AsyncSession,
    async_sessionmaker,
    create_async_engine,
)
from sqlalchemy.pool import NullPool, StaticPool

from pymold.config import get_settings


def build_engine(
    database_url: str | None = None,
    echo: bool | None = None,
    use_null_pool: bool = False,
) -> AsyncEngine:
    settings = get_settings()
    url = database_url or settings.database_url
    sql_echo = settings.sql_echo if echo is None else echo

    kwargs: dict = {"echo": sql_echo, "future": True}
    if url.startswith("sqlite"):
        kwargs["connect_args"] = {"check_same_thread": False}
        if ":memory:" in url:
            kwargs["poolclass"] = StaticPool
        elif use_null_pool:
            kwargs["poolclass"] = NullPool
    else:
        if "asyncpg" in url:
            kwargs["connect_args"] = {
                "server_settings": {"application_name": settings.app_name.lower()}
            }
        if use_null_pool:
            kwargs["poolclass"] = NullPool
        else:
            kwargs["pool_pre_ping"] = True
            kwargs["pool_size"] = settings.db_pool_size
            kwargs["max_overflow"] = settings.db_max_overflow
            kwargs["pool_timeout"] = settings.db_pool_timeout
            kwargs["pool_recycle"] = settings.db_pool_recycle

    return create_async_engine(url, **kwargs)


class DatabaseManager:
    """Singleton AsyncEngine and AsyncSession factory manager with safe lifecycle disposal."""

    def __init__(self) -> None:
        self._engine: AsyncEngine | None = None
        self._session_factory: async_sessionmaker[AsyncSession] | None = None
        self._database_url: str | None = None
        self._echo: bool | None = None
        self._use_null_pool: bool = False

    def init(
        self,
        database_url: str | None = None,
        echo: bool | None = None,
        use_null_pool: bool = False,
    ) -> AsyncEngine:
        settings = get_settings()
        resolved_url = database_url or settings.database_url
        resolved_echo = settings.sql_echo if echo is None else echo

        # Idempotent reuse when already initialized with identical parameters
        if (
            self._engine is not None
            and self._database_url == resolved_url
            and self._echo == resolved_echo
            and self._use_null_pool == use_null_pool
        ):
            return self._engine

        # Release previous engine pool before replacing so connections never leak
        if self._engine is not None:
            self._engine.sync_engine.dispose()

        self._engine = build_engine(
            database_url=resolved_url,
            echo=resolved_echo,
            use_null_pool=use_null_pool,
        )
        self._database_url = resolved_url
        self._echo = resolved_echo
        self._use_null_pool = use_null_pool
        self._session_factory = async_sessionmaker(
            bind=self._engine,
            class_=AsyncSession,
            expire_on_commit=False,
            autoflush=False,
        )
        return self._engine

    @property
    def engine(self) -> AsyncEngine:
        if self._engine is None:
            self.init()
        assert self._engine is not None
        return self._engine

    @property
    def session_factory(self) -> async_sessionmaker[AsyncSession]:
        if self._session_factory is None:
            self.init()
        assert self._session_factory is not None
        return self._session_factory

    async def dispose(self) -> None:
        if self._engine is not None:
            engine = self._engine
            self._engine = None
            self._session_factory = None
            self._database_url = None
            self._echo = None
            self._use_null_pool = False
            await engine.dispose()


db_manager = DatabaseManager()


async def get_db_session() -> AsyncGenerator[AsyncSession, None]:
    async with db_manager.session_factory() as session:
        try:
            yield session
            await session.commit()
        except Exception:
            await session.rollback()
            raise
