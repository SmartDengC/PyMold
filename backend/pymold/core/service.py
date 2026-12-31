import math
from typing import Any, Generic, Sequence, Type, TypeVar

from sqlalchemy.ext.asyncio import AsyncSession

from pymold.context import get_comm_data
from pymold.core.exceptions import BusinessException
from pymold.core.model import BasePO, BaseTreePO, now_local
from pymold.core.query_builder import camel_to_snake, coerce_value, get_model_columns, resolve_column
from pymold.core.repository import BaseRepository, BaseTreeRepository
from pymold.core.schema import BaseSchema, BaseTreeSchema, QueryBody, ResultPage, SelectItem

ModelT = TypeVar("ModelT", bound=BasePO)
SchemaT = TypeVar("SchemaT", bound=BaseSchema)
TreeModelT = TypeVar("TreeModelT", bound=BaseTreePO)
TreeSchemaT = TypeVar("TreeSchemaT", bound=BaseTreeSchema)

_PROTECTED_AUDIT_FIELDS = frozenset({"id", "create_time", "create_user", "update_time", "update_user", "deleted"})


class BaseService(Generic[ModelT, SchemaT]):
    """Generic CRUD service with decorate, delete_sync, and save_data extension hooks."""

    model: Type[ModelT]
    schema: Type[SchemaT]
    repository_class: Type[BaseRepository] = BaseRepository

    def __init__(self, session: AsyncSession) -> None:
        self.session = session
        self.repo: BaseRepository[ModelT] = self.repository_class(session, self.model)

    # ---- Conversion & Extension Hooks ----

    def to_schema(self, entity: ModelT) -> SchemaT:
        return self.schema.model_validate(entity)

    async def decorate(self, objs: list[SchemaT]) -> list[SchemaT]:
        """Override in subclasses to batch-enrich DTO display fields (avoid N+1 queries)."""
        return objs

    async def delete_sync(self, objs: list[ModelT]) -> None:
        """Override in subclasses to cascade-delete dependent child tables in the same transaction."""
        return None

    async def get_identity_map_by_ids(self, ids: Sequence[int]) -> dict[int, SchemaT]:
        """Batch-fetch active entities by IDs as {id: schema} to support N+1-free decorate()."""
        unique_ids = list({int(i) for i in ids if i is not None})
        if not unique_ids:
            return {}
        entities = await self.repo.get_by_ids(unique_ids)
        return {entity.id: self.to_schema(entity) for entity in entities}

    def _extract_model_values(self, raw_obj: dict[str, Any]) -> dict[str, Any]:
        columns = get_model_columns(self.model)
        values: dict[str, Any] = {}
        for key, val in raw_obj.items():
            col_name = key if key in columns else camel_to_snake(key)
            if col_name not in columns or col_name in _PROTECTED_AUDIT_FIELDS:
                continue
            values[col_name] = coerce_value(columns[col_name], val)
        return values

    def _extract_filter_values(self, raw_obj: dict[str, Any], include_id: bool = False) -> dict[str, Any]:
        columns = get_model_columns(self.model)
        filters: dict[str, Any] = {}
        for key, val in raw_obj.items():
            if val is None or val == "":
                continue
            col_name = key if key in columns else camel_to_snake(key)
            if col_name not in columns:
                continue
            if col_name == "id" and not include_id:
                continue
            if col_name == "deleted":
                continue
            filters[col_name] = val
        return filters

    # ---- Write Operations ----

    async def save_data(self, obj: dict[str, Any]) -> SchemaT:
        """Unified create/update entry point. Subclasses may override for validation or side effects."""
        comm = get_comm_data()
        now = now_local()
        raw_id = obj.get("id")
        values = self._extract_model_values(obj)

        if raw_id is not None and str(raw_id).strip() != "":
            entity = await self.repo.get_by_id(int(raw_id))
            if entity is None:
                raise BusinessException(f"记录不存在或已删除: id={raw_id}", code="NOT_FOUND")
            for k, v in values.items():
                setattr(entity, k, v)
            entity.update_time = now
            entity.update_user = comm.audit_user
            await self.session.flush()
            await self.session.refresh(entity)
        else:
            entity = self.model(**values)
            entity.create_time = now
            entity.update_time = now
            entity.create_user = comm.audit_user
            entity.update_user = comm.audit_user
            entity.deleted = 0
            entity = await self.repo.add(entity)

        dto = self.to_schema(entity)
        decorated = await self.decorate([dto])
        return decorated[0]

    async def upsert_data(
        self,
        obj: dict[str, Any],
        unique_field: str,
        unique_field_value: Any = None,
    ) -> SchemaT:
        lookup_value = unique_field_value
        if lookup_value is None:
            lookup_value = obj.get(unique_field)
            if lookup_value is None:
                lookup_value = obj.get(camel_to_snake(unique_field))
        if lookup_value is None:
            raise BusinessException(f"upsertData 缺少唯一字段值: {unique_field}", code="INVALID_PARAM")

        existing = await self.repo.get_by_field(unique_field, lookup_value)
        payload = dict(obj)
        if existing:
            payload["id"] = existing[0].id
        else:
            payload.pop("id", None)
        return await self.save_data(payload)

    async def save_batch_data(self, objs: list[dict[str, Any]]) -> list[SchemaT]:
        results: list[SchemaT] = []
        for obj in objs:
            results.append(await self.save_data(obj))
        return results

    async def _delete_entities(self, entities: list[ModelT]) -> int:
        if not entities:
            return 0
        await self.delete_sync(entities)
        comm = get_comm_data()
        return await self.repo.soft_delete_entities(entities, update_user=comm.audit_user)

    async def delete(self, obj_id: int) -> int:
        entity = await self.repo.get_by_id(obj_id)
        if entity is None:
            return 0
        return await self._delete_entities([entity])

    async def delete_batch(self, ids: Sequence[int]) -> int:
        entities = await self.repo.get_by_ids(ids)
        return await self._delete_entities(entities)

    async def delete_objs(self, objs: list[dict[str, Any]]) -> int:
        ids = [int(item["id"]) for item in objs if item.get("id") is not None]
        return await self.delete_batch(ids)

    async def delete_by_query_obj(self, obj: dict[str, Any]) -> int:
        filters = self._extract_filter_values(obj, include_id=True)
        if not filters:
            raise BusinessException("deleteByQueryObj 至少需要一个过滤条件", code="INVALID_PARAM")
        entities = await self.repo.get_by_filters(filters)
        return await self._delete_entities(entities)

    async def delete_by_field(self, field: str, value: Any) -> int:
        entities = await self.repo.get_by_field(field, value)
        return await self._delete_entities(entities)

    async def delete_batch_by_field(self, field: str, values: Sequence[Any]) -> int:
        entities = await self.repo.get_batch_by_field(field, values)
        return await self._delete_entities(entities)

    # ---- Read Operations ----

    async def _decorate_entities(self, entities: list[ModelT]) -> list[SchemaT]:
        if not entities:
            return []
        dtos = [self.to_schema(e) for e in entities]
        return await self.decorate(dtos)

    async def get_by_id(self, obj_id: int) -> SchemaT | None:
        entity = await self.repo.get_by_id(obj_id)
        if entity is None:
            return None
        decorated = await self._decorate_entities([entity])
        return decorated[0]

    async def get_by_ids(self, ids: Sequence[int]) -> list[SchemaT]:
        entities = await self.repo.get_by_ids(ids)
        return await self._decorate_entities(entities)

    async def get_all(self) -> list[SchemaT]:
        entities = await self.repo.get_all()
        return await self._decorate_entities(entities)

    async def get_by_field(self, field: str, value: Any) -> list[SchemaT]:
        entities = await self.repo.get_by_field(field, value)
        return await self._decorate_entities(entities)

    async def get_batch_by_field(self, field: str, values: Sequence[Any]) -> list[SchemaT]:
        entities = await self.repo.get_batch_by_field(field, values)
        return await self._decorate_entities(entities)

    async def get_by_obj(self, obj: dict[str, Any]) -> list[SchemaT]:
        filters = self._extract_filter_values(obj, include_id=True)
        entities = await self.repo.get_by_filters(filters)
        return await self._decorate_entities(entities)

    async def custom_query(self, query_body: QueryBody | None) -> ResultPage[SchemaT]:
        entities, total = await self.repo.custom_query(query_body)
        records = await self._decorate_entities(entities)

        page_num = query_body.page_by.page_num if query_body and query_body.page_by else 1
        page_size = (
            query_body.page_by.page_size
            if query_body and query_body.page_by
            else (total if total > 0 else 20)
        )
        total_page = math.ceil(total / page_size) if page_size > 0 and total > 0 else 0

        return ResultPage[SchemaT](
            page_num=page_num,
            page_size=page_size,
            total_record=total,
            total_page=total_page,
            records=records,
        )

    def _to_select_items(
        self,
        dtos: list[SchemaT],
        label_field: str = "name",
        value_field: str = "id",
    ) -> list[SelectItem]:
        label_snake = camel_to_snake(label_field or "name")
        value_snake = camel_to_snake(value_field or "id")
        items: list[SelectItem] = []
        for dto in dtos:
            dumped = dto.model_dump(by_alias=False)
            label = dumped.get(label_snake, dumped.get(label_field, ""))
            value = dumped.get(value_snake, dumped.get(value_field))
            items.append(SelectItem(label=str(label if label is not None else ""), value=value))
        return items

    async def get_select_items(self, label_field: str = "name", value_field: str = "id") -> list[SelectItem]:
        dtos = await self.get_all()
        return self._to_select_items(dtos, label_field=label_field, value_field=value_field)

    async def get_select_items_by_field(
        self,
        field: str,
        value: Any,
        label_field: str = "name",
        value_field: str = "id",
    ) -> list[SelectItem]:
        dtos = await self.get_by_field(field, value)
        return self._to_select_items(dtos, label_field=label_field, value_field=value_field)

    async def get_select_items_by_obj(
        self,
        obj: dict[str, Any],
        label_field: str = "name",
        value_field: str = "id",
    ) -> list[SelectItem]:
        dtos = await self.get_by_obj(obj)
        return self._to_select_items(dtos, label_field=label_field, value_field=value_field)

    async def get_select_items_by_custom_query(
        self,
        query_body: QueryBody | None,
        label_field: str = "name",
        value_field: str = "id",
    ) -> list[SelectItem]:
        page = await self.custom_query(query_body)
        return self._to_select_items(page.records, label_field=label_field, value_field=value_field)

    async def count_by_obj(self, obj: dict[str, Any]) -> int:
        filters = self._extract_filter_values(obj, include_id=True)
        return await self.repo.count_by_filters(filters)

    async def count_by_field(self, field: str, value: Any) -> int:
        # Validate field exists even if value is empty
        resolve_column(self.model, field)
        return await self.repo.count_by_filters({field: value})

    async def exist(self, obj: dict[str, Any]) -> bool:
        """Uniqueness check used by frontend useValidateUnique: excludes obj.id when editing."""
        raw_id = obj.get("id")
        exclude_id = int(raw_id) if raw_id is not None and str(raw_id).strip() != "" else None
        filters = self._extract_filter_values(obj, include_id=False)
        if not filters:
            return False
        count = await self.repo.count_by_filters(filters, exclude_id=exclude_id)
        return count > 0


class BaseTreeService(BaseService[TreeModelT, TreeSchemaT]):
    """Generic tree service managing 3-digit hierarchical tree_code, ordering, and cascade deletion."""

    repository_class: Type[BaseTreeRepository] = BaseTreeRepository
    repo: BaseTreeRepository[TreeModelT]

    async def _generate_next_tree_code(self, parent_id: int) -> str:
        prefix = ""
        if parent_id != 0:
            parent = await self.repo.get_by_id(parent_id)
            if parent is None:
                raise BusinessException(f"父节点不存在: parentId={parent_id}", code="NOT_FOUND")
            prefix = parent.tree_code

        max_code = await self.repo.get_max_child_tree_code(parent_id)
        if not max_code:
            next_num = 1
        else:
            suffix = max_code[len(prefix) :] if prefix and max_code.startswith(prefix) else max_code[-3:]
            try:
                next_num = int(suffix) + 1
            except ValueError:
                next_num = 1
        return f"{prefix}{next_num:03d}"

    async def save_data(self, obj: dict[str, Any]) -> TreeSchemaT:
        comm = get_comm_data()
        now = now_local()
        raw_id = obj.get("id")
        values = self._extract_model_values(obj)

        # Normalize parent_id (default 0 for root)
        parent_id_val = values.get("parent_id")
        if parent_id_val is None or str(parent_id_val).strip() == "":
            parent_id = 0
        else:
            parent_id = int(parent_id_val)
        values["parent_id"] = parent_id
        # tree_code is managed by the service, not overwritten directly by client
        values.pop("tree_code", None)

        if raw_id is not None and str(raw_id).strip() != "":
            entity = await self.repo.get_by_id(int(raw_id))
            if entity is None:
                raise BusinessException(f"树节点不存在或已删除: id={raw_id}", code="NOT_FOUND")
            old_parent_id = entity.parent_id
            old_tree_code = entity.tree_code

            if parent_id != old_parent_id:
                if parent_id == entity.id:
                    raise BusinessException("不能将节点设为自身的父节点", code="INVALID_TREE_MOVE")
                if parent_id != 0:
                    new_parent = await self.repo.get_by_id(parent_id)
                    if new_parent is None:
                        raise BusinessException(f"目标父节点不存在: parentId={parent_id}", code="NOT_FOUND")
                    if new_parent.tree_code.startswith(old_tree_code):
                        raise BusinessException("不能将节点移动到其子节点下", code="INVALID_TREE_MOVE")

                new_tree_code = await self._generate_next_tree_code(parent_id)
                descendants = await self.repo.get_descendants_including_self(old_tree_code)
                for node in descendants:
                    if node.id == entity.id:
                        continue
                    node.tree_code = new_tree_code + node.tree_code[len(old_tree_code) :]
                    node.update_time = now
                    node.update_user = comm.audit_user
                entity.tree_code = new_tree_code

            for k, v in values.items():
                setattr(entity, k, v)
            entity.update_time = now
            entity.update_user = comm.audit_user
            await self.session.flush()
            await self.session.refresh(entity)
        else:
            tree_code = await self._generate_next_tree_code(parent_id)
            if "sequence" not in values or values["sequence"] is None:
                siblings = await self.repo.get_children(parent_id)
                values["sequence"] = (max((s.sequence for s in siblings), default=0)) + 10
            entity = self.model(**values)
            entity.tree_code = tree_code
            entity.create_time = now
            entity.update_time = now
            entity.create_user = comm.audit_user
            entity.update_user = comm.audit_user
            entity.deleted = 0
            entity = await self.repo.add(entity)

        dto = self.to_schema(entity)
        decorated = await self.decorate([dto])
        return decorated[0]

    async def get_children(self, parent_id: int) -> list[TreeSchemaT]:
        entities = await self.repo.get_children(parent_id)
        return await self._decorate_entities(entities)

    async def get_roots(self) -> list[TreeSchemaT]:
        entities = await self.repo.get_roots()
        return await self._decorate_entities(entities)

    async def get_root(self) -> TreeSchemaT | None:
        roots = await self.get_roots()
        return roots[0] if roots else None

    def _assemble_tree(
        self,
        nodes: list[TreeSchemaT],
        root_parent_id: int = 0,
        max_level: int | None = None,
    ) -> list[TreeSchemaT]:
        by_parent: dict[int, list[TreeSchemaT]] = {}
        for node in nodes:
            node.children = []
            pid = node.parent_id or 0
            by_parent.setdefault(pid, []).append(node)

        def attach(parent_id: int, depth: int) -> list[TreeSchemaT]:
            children = by_parent.get(parent_id, [])
            if max_level is not None and depth >= max_level:
                for child in children:
                    child.children = []
                return children
            for child in children:
                child.children = attach(child.id, depth + 1) if child.id is not None else []
            return children

        return attach(root_parent_id, 1)

    async def get_trees(self, level: int | None = None) -> list[TreeSchemaT]:
        entities = await self.repo.get_all()
        dtos = await self._decorate_entities(entities)
        return self._assemble_tree(dtos, root_parent_id=0, max_level=level)

    async def get_tree(self, level: int | None = None) -> TreeSchemaT | None:
        trees = await self.get_trees(level=level)
        return trees[0] if trees else None

    async def get_tree_by_id(self, obj_id: int, level: int | None = None) -> TreeSchemaT | None:
        root_entity = await self.repo.get_by_id(obj_id)
        if root_entity is None:
            return None
        entities = await self.repo.get_descendants_including_self(root_entity.tree_code)
        dtos = await self._decorate_entities(entities)
        node_map = {dto.id: dto for dto in dtos}
        root_dto = node_map.get(obj_id)
        if root_dto is None:
            return None
        root_dto.children = self._assemble_tree(
            [d for d in dtos if d.id != obj_id],
            root_parent_id=obj_id,
            max_level=(level - 1) if level is not None and level > 1 else (0 if level == 1 else None),
        )
        if level == 1:
            root_dto.children = []
        return root_dto

    async def get_absolute_path(self, obj_id: int) -> list[TreeSchemaT]:
        entity = await self.repo.get_by_id(obj_id)
        if entity is None:
            return []
        code = entity.tree_code
        prefixes = [code[:i] for i in range(3, len(code) + 1, 3)]
        if not prefixes:
            return await self._decorate_entities([entity])
        ancestors = await self.repo.get_by_tree_codes(prefixes)
        return await self._decorate_entities(ancestors)

    async def _swap_sibling(self, obj_id: int, direction: int) -> bool:
        entity = await self.repo.get_by_id(obj_id)
        if entity is None:
            raise BusinessException(f"节点不存在: id={obj_id}", code="NOT_FOUND")
        siblings = await self.repo.get_children(entity.parent_id)
        idx = next((i for i, s in enumerate(siblings) if s.id == obj_id), None)
        if idx is None:
            return False
        target_idx = idx + direction
        if target_idx < 0 or target_idx >= len(siblings):
            return False

        # Ensure strictly increasing distinct sequence values before swapping
        comm = get_comm_data()
        now = now_local()
        for pos, sib in enumerate(siblings):
            sib.sequence = (pos + 1) * 10
        siblings[idx].sequence, siblings[target_idx].sequence = (
            siblings[target_idx].sequence,
            siblings[idx].sequence,
        )
        siblings[idx].update_time = now
        siblings[idx].update_user = comm.audit_user
        siblings[target_idx].update_time = now
        siblings[target_idx].update_user = comm.audit_user
        await self.session.flush()
        return True

    async def move_up(self, obj_id: int) -> bool:
        return await self._swap_sibling(obj_id, direction=-1)

    async def move_down(self, obj_id: int) -> bool:
        return await self._swap_sibling(obj_id, direction=1)

    async def delete_tree(self, obj_id: int) -> int:
        entity = await self.repo.get_by_id(obj_id)
        if entity is None:
            return 0
        subtree = await self.repo.get_descendants_including_self(entity.tree_code)
        return await self._delete_entities(subtree)

    async def delete_trees(self, ids: Sequence[int]) -> int:
        if not ids:
            return 0
        collected: dict[int, TreeModelT] = {}
        for obj_id in ids:
            entity = await self.repo.get_by_id(obj_id)
            if entity is None:
                continue
            for node in await self.repo.get_descendants_including_self(entity.tree_code):
                collected[node.id] = node
        return await self._delete_entities(list(collected.values()))
