from typing import Any, Generic, Sequence, Type, TypeVar

from sqlalchemy import Select, asc, desc, func, select
from sqlalchemy.ext.asyncio import AsyncSession

from pymold.core.model import BasePO, BaseTreePO, now_local
from pymold.core.query_builder import apply_query_body, coerce_value, resolve_column
from pymold.core.schema import QueryBody

ModelT = TypeVar("ModelT", bound=BasePO)
TreeModelT = TypeVar("TreeModelT", bound=BaseTreePO)


class BaseRepository(Generic[ModelT]):
    """Generic async SQLAlchemy repository enforcing deleted=0 logical filtering."""

    model: Type[ModelT]

    def __init__(self, session: AsyncSession, model: Type[ModelT] | None = None) -> None:
        self.session = session
        if model is not None:
            self.model = model

    def _base_select(self) -> Select[tuple[ModelT]]:
        return select(self.model).where(self.model.deleted == 0)

    def _default_orders(self) -> list[Any]:
        return [asc(self.model.sequence), desc(self.model.id)]

    async def get_by_id(self, obj_id: int) -> ModelT | None:
        stmt = self._base_select().where(self.model.id == obj_id)
        result = await self.session.execute(stmt)
        return result.scalar_one_or_none()

    async def get_by_ids(self, ids: Sequence[int]) -> list[ModelT]:
        if not ids:
            return []
        stmt = self._base_select().where(self.model.id.in_(list(ids))).order_by(*self._default_orders())
        result = await self.session.execute(stmt)
        return list(result.scalars().all())

    async def get_all(self) -> list[ModelT]:
        stmt = self._base_select().order_by(*self._default_orders())
        result = await self.session.execute(stmt)
        return list(result.scalars().all())

    async def get_by_field(self, field: str, value: Any) -> list[ModelT]:
        col = resolve_column(self.model, field)
        stmt = self._base_select().where(col == coerce_value(col, value)).order_by(*self._default_orders())
        result = await self.session.execute(stmt)
        return list(result.scalars().all())

    async def get_batch_by_field(self, field: str, values: Sequence[Any]) -> list[ModelT]:
        if not values:
            return []
        col = resolve_column(self.model, field)
        coerced = [coerce_value(col, v) for v in values]
        stmt = self._base_select().where(col.in_(coerced)).order_by(*self._default_orders())
        result = await self.session.execute(stmt)
        return list(result.scalars().all())

    async def get_by_filters(
        self,
        filters: dict[str, Any],
        exclude_id: int | None = None,
    ) -> list[ModelT]:
        stmt = self._base_select()
        for field, value in filters.items():
            if value is None:
                continue
            col = resolve_column(self.model, field)
            stmt = stmt.where(col == coerce_value(col, value))
        if exclude_id is not None:
            stmt = stmt.where(self.model.id != exclude_id)
        stmt = stmt.order_by(*self._default_orders())
        result = await self.session.execute(stmt)
        return list(result.scalars().all())

    async def count_by_filters(
        self,
        filters: dict[str, Any],
        exclude_id: int | None = None,
    ) -> int:
        stmt = select(func.count(self.model.id)).where(self.model.deleted == 0)
        for field, value in filters.items():
            if value is None:
                continue
            col = resolve_column(self.model, field)
            stmt = stmt.where(col == coerce_value(col, value))
        if exclude_id is not None:
            stmt = stmt.where(self.model.id != exclude_id)
        result = await self.session.execute(stmt)
        return int(result.scalar_one())

    async def custom_query(self, query_body: QueryBody | None) -> tuple[list[ModelT], int]:
        filtered_stmt = apply_query_body(self._base_select(), self.model, query_body, default_orders=None)
        count_stmt = select(func.count()).select_from(filtered_stmt.subquery())
        total = int((await self.session.execute(count_stmt)).scalar_one())

        ordered_stmt = apply_query_body(
            self._base_select(),
            self.model,
            query_body,
            default_orders=self._default_orders(),
        )
        if query_body and query_body.page_by:
            offset = (query_body.page_by.page_num - 1) * query_body.page_by.page_size
            ordered_stmt = ordered_stmt.offset(offset).limit(query_body.page_by.page_size)

        result = await self.session.execute(ordered_stmt)
        return list(result.scalars().all()), total

    async def add(self, entity: ModelT) -> ModelT:
        self.session.add(entity)
        await self.session.flush()
        await self.session.refresh(entity)
        return entity

    async def soft_delete_entities(self, entities: Sequence[ModelT], update_user: str) -> int:
        now = now_local()
        count = 0
        for entity in entities:
            if entity.deleted == 0:
                entity.deleted = 1
                entity.update_time = now
                entity.update_user = update_user
                count += 1
        if count:
            await self.session.flush()
        return count


class BaseTreeRepository(BaseRepository[TreeModelT]):
    """Tree-specific repository with tree_code prefix queries and sibling lookup."""

    def _default_orders(self) -> list[Any]:
        return [asc(self.model.sequence), asc(self.model.tree_code), asc(self.model.id)]

    async def get_children(self, parent_id: int) -> list[TreeModelT]:
        stmt = (
            self._base_select()
            .where(self.model.parent_id == parent_id)
            .order_by(*self._default_orders())
        )
        result = await self.session.execute(stmt)
        return list(result.scalars().all())

    async def get_roots(self) -> list[TreeModelT]:
        return await self.get_children(0)

    async def get_descendants_including_self(self, tree_code: str) -> list[TreeModelT]:
        stmt = (
            self._base_select()
            .where(self.model.tree_code.like(f"{tree_code}%"))
            .order_by(*self._default_orders())
        )
        result = await self.session.execute(stmt)
        return list(result.scalars().all())

    async def get_by_tree_codes(self, tree_codes: Sequence[str]) -> list[TreeModelT]:
        if not tree_codes:
            return []
        stmt = (
            self._base_select()
            .where(self.model.tree_code.in_(list(tree_codes)))
            .order_by(asc(self.model.tree_code))
        )
        result = await self.session.execute(stmt)
        return list(result.scalars().all())

    async def get_max_child_tree_code(self, parent_id: int) -> str | None:
        """Scan ALL siblings (including soft-deleted) so newly generated tree_code never collides."""
        stmt = select(func.max(self.model.tree_code)).where(self.model.parent_id == parent_id)
        result = await self.session.execute(stmt)
        return result.scalar_one_or_none()
