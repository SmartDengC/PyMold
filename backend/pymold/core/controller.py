from collections.abc import Callable
from typing import Any, Generic, Type, TypeVar

from fastapi import APIRouter, Body, Depends
from sqlalchemy.ext.asyncio import AsyncSession

from pymold.core.schema import (
    BatchFieldRequest,
    CustomQueryRequest,
    FieldRequest,
    IdRequest,
    IdsRequest,
    ObjRequest,
    ObjsRequest,
    ParentIdRequest,
    RespResult,
    SelectItemsByCustomQueryRequest,
    SelectItemsByFieldRequest,
    SelectItemsByObjRequest,
    SelectItemsRequest,
    TreeByIdRequest,
    TreeLevelRequest,
    UpsertRequest,
)
from pymold.core.service import BaseService, BaseTreeService
from pymold.db import get_db_session

ServiceT = TypeVar("ServiceT", bound=BaseService)
TreeServiceT = TypeVar("TreeServiceT", bound=BaseTreeService)


class BaseController(Generic[ServiceT]):
    """Generic FastAPI router factory exposing standard POST /{prefix}/{method} endpoints."""

    prefix: str
    service_class: Type[ServiceT]
    tags: list[str]
    session_dependency: Callable[..., Any] = staticmethod(get_db_session)

    def __init__(
        self,
        prefix: str | None = None,
        service_class: Type[ServiceT] | None = None,
        tags: list[str] | None = None,
        session_dependency: Callable[..., Any] | None = None,
    ) -> None:
        if prefix is not None:
            self.prefix = prefix
        if service_class is not None:
            self.service_class = service_class
        if session_dependency is not None:
            self.session_dependency = session_dependency
        self.tags = tags or [self.prefix.lstrip("/")]
        normalized_prefix = self.prefix if self.prefix.startswith("/") else f"/{self.prefix}"
        self.router = APIRouter(prefix=normalized_prefix, tags=self.tags)
        self._register_base_routes()
        self.register_custom_routes()

    def register_custom_routes(self) -> None:
        """Override in subclasses to mount additional module-specific RPC routes."""

    def _service(self, session: AsyncSession) -> ServiceT:
        return self.service_class(session)

    def _register_base_routes(self) -> None:
        router = self.router
        session_dep = self.session_dependency

        @router.post("/test", response_model=RespResult[dict[str, Any]])
        async def test() -> RespResult[dict[str, Any]]:
            return RespResult.ok({"service": self.prefix.lstrip("/"), "status": "ok"})

        @router.post("/saveData", response_model=RespResult[Any])
        async def save_data(
            req: ObjRequest,
            session: AsyncSession = Depends(session_dep),
        ) -> RespResult[Any]:
            data = await self._service(session).save_data(req.obj)
            return RespResult.ok(data, message="保存成功")

        @router.post("/upsertData", response_model=RespResult[Any])
        async def upsert_data(
            req: UpsertRequest,
            session: AsyncSession = Depends(session_dep),
        ) -> RespResult[Any]:
            data = await self._service(session).upsert_data(
                req.obj, req.unique_field, req.unique_field_value
            )
            return RespResult.ok(data, message="保存成功")

        @router.post("/saveBatchData", response_model=RespResult[list[Any]])
        async def save_batch_data(
            req: ObjsRequest,
            session: AsyncSession = Depends(session_dep),
        ) -> RespResult[list[Any]]:
            data = await self._service(session).save_batch_data(req.objs)
            return RespResult.ok(data, message="批量保存成功")

        @router.post("/delete", response_model=RespResult[int])
        async def delete(
            req: IdRequest,
            session: AsyncSession = Depends(session_dep),
        ) -> RespResult[int]:
            count = await self._service(session).delete(req.id)
            return RespResult.ok(count, message="删除成功")

        @router.post("/deleteBatch", response_model=RespResult[int])
        async def delete_batch(
            req: IdsRequest,
            session: AsyncSession = Depends(session_dep),
        ) -> RespResult[int]:
            count = await self._service(session).delete_batch(req.ids)
            return RespResult.ok(count, message="批量删除成功")

        @router.post("/deleteObjs", response_model=RespResult[int])
        async def delete_objs(
            req: ObjsRequest,
            session: AsyncSession = Depends(session_dep),
        ) -> RespResult[int]:
            count = await self._service(session).delete_objs(req.objs)
            return RespResult.ok(count, message="删除成功")

        @router.post("/deleteByQueryObj", response_model=RespResult[int])
        async def delete_by_query_obj(
            req: ObjRequest,
            session: AsyncSession = Depends(session_dep),
        ) -> RespResult[int]:
            count = await self._service(session).delete_by_query_obj(req.obj)
            return RespResult.ok(count, message="删除成功")

        @router.post("/deleteByField", response_model=RespResult[int])
        async def delete_by_field(
            req: FieldRequest,
            session: AsyncSession = Depends(session_dep),
        ) -> RespResult[int]:
            count = await self._service(session).delete_by_field(req.field, req.value)
            return RespResult.ok(count, message="删除成功")

        @router.post("/deleteBatchByField", response_model=RespResult[int])
        async def delete_batch_by_field(
            req: BatchFieldRequest,
            session: AsyncSession = Depends(session_dep),
        ) -> RespResult[int]:
            count = await self._service(session).delete_batch_by_field(req.field, req.values)
            return RespResult.ok(count, message="批量删除成功")

        @router.post("/getById", response_model=RespResult[Any])
        async def get_by_id(
            req: IdRequest,
            session: AsyncSession = Depends(session_dep),
        ) -> RespResult[Any]:
            data = await self._service(session).get_by_id(req.id)
            return RespResult.ok(data)

        @router.post("/getByIds", response_model=RespResult[list[Any]])
        async def get_by_ids(
            req: IdsRequest,
            session: AsyncSession = Depends(session_dep),
        ) -> RespResult[list[Any]]:
            data = await self._service(session).get_by_ids(req.ids)
            return RespResult.ok(data)

        @router.post("/getAll", response_model=RespResult[list[Any]])
        async def get_all(
            _req: dict[str, Any] = Body(default_factory=dict),
            session: AsyncSession = Depends(session_dep),
        ) -> RespResult[list[Any]]:
            data = await self._service(session).get_all()
            return RespResult.ok(data)

        @router.post("/getByField", response_model=RespResult[list[Any]])
        async def get_by_field(
            req: FieldRequest,
            session: AsyncSession = Depends(session_dep),
        ) -> RespResult[list[Any]]:
            data = await self._service(session).get_by_field(req.field, req.value)
            return RespResult.ok(data)

        @router.post("/getBatchByField", response_model=RespResult[list[Any]])
        async def get_batch_by_field(
            req: BatchFieldRequest,
            session: AsyncSession = Depends(session_dep),
        ) -> RespResult[list[Any]]:
            data = await self._service(session).get_batch_by_field(req.field, req.values)
            return RespResult.ok(data)

        @router.post("/getByObj", response_model=RespResult[list[Any]])
        async def get_by_obj(
            req: ObjRequest,
            session: AsyncSession = Depends(session_dep),
        ) -> RespResult[list[Any]]:
            data = await self._service(session).get_by_obj(req.obj)
            return RespResult.ok(data)

        @router.post("/customQuery", response_model=RespResult[Any])
        async def custom_query(
            req: CustomQueryRequest = Body(default_factory=CustomQueryRequest),
            session: AsyncSession = Depends(session_dep),
        ) -> RespResult[Any]:
            data = await self._service(session).custom_query(req.query_body)
            return RespResult.ok(data)

        @router.post("/getSelectItems", response_model=RespResult[list[Any]])
        async def get_select_items(
            req: SelectItemsRequest = Body(default_factory=SelectItemsRequest),
            session: AsyncSession = Depends(session_dep),
        ) -> RespResult[list[Any]]:
            data = await self._service(session).get_select_items(
                label_field=req.label_field, value_field=req.value_field
            )
            return RespResult.ok(data)

        @router.post("/getSelectItemsByField", response_model=RespResult[list[Any]])
        async def get_select_items_by_field(
            req: SelectItemsByFieldRequest,
            session: AsyncSession = Depends(session_dep),
        ) -> RespResult[list[Any]]:
            data = await self._service(session).get_select_items_by_field(
                field=req.field,
                value=req.value,
                label_field=req.label_field,
                value_field=req.value_field,
            )
            return RespResult.ok(data)

        @router.post("/getSelectItemsByObj", response_model=RespResult[list[Any]])
        async def get_select_items_by_obj(
            req: SelectItemsByObjRequest,
            session: AsyncSession = Depends(session_dep),
        ) -> RespResult[list[Any]]:
            data = await self._service(session).get_select_items_by_obj(
                obj=req.obj,
                label_field=req.label_field,
                value_field=req.value_field,
            )
            return RespResult.ok(data)

        @router.post("/getSelectItemsByCustomQuery", response_model=RespResult[list[Any]])
        async def get_select_items_by_custom_query(
            req: SelectItemsByCustomQueryRequest = Body(default_factory=SelectItemsByCustomQueryRequest),
            session: AsyncSession = Depends(session_dep),
        ) -> RespResult[list[Any]]:
            data = await self._service(session).get_select_items_by_custom_query(
                query_body=req.query_body,
                label_field=req.label_field,
                value_field=req.value_field,
            )
            return RespResult.ok(data)

        @router.post("/countByObj", response_model=RespResult[int])
        async def count_by_obj(
            req: ObjRequest,
            session: AsyncSession = Depends(session_dep),
        ) -> RespResult[int]:
            data = await self._service(session).count_by_obj(req.obj)
            return RespResult.ok(data)

        @router.post("/countByField", response_model=RespResult[int])
        async def count_by_field(
            req: FieldRequest,
            session: AsyncSession = Depends(session_dep),
        ) -> RespResult[int]:
            data = await self._service(session).count_by_field(req.field, req.value)
            return RespResult.ok(data)

        @router.post("/exist", response_model=RespResult[bool])
        async def exist(
            req: ObjRequest,
            session: AsyncSession = Depends(session_dep),
        ) -> RespResult[bool]:
            data = await self._service(session).exist(req.obj)
            return RespResult.ok(data)


class BaseTreeController(BaseController[TreeServiceT]):
    """Generic tree controller inheriting BaseController and adding tree RPC endpoints."""

    def _register_base_routes(self) -> None:
        super()._register_base_routes()
        router = self.router
        session_dep = self.session_dependency

        @router.post("/testTree", response_model=RespResult[dict[str, Any]])
        async def test_tree() -> RespResult[dict[str, Any]]:
            return RespResult.ok({"service": self.prefix.lstrip("/"), "tree": True, "status": "ok"})

        @router.post("/getChildren", response_model=RespResult[list[Any]])
        async def get_children(
            req: ParentIdRequest = Body(default_factory=ParentIdRequest),
            session: AsyncSession = Depends(session_dep),
        ) -> RespResult[list[Any]]:
            data = await self._service(session).get_children(req.parent_id)
            return RespResult.ok(data)

        @router.post("/getRoots", response_model=RespResult[list[Any]])
        async def get_roots(
            _req: dict[str, Any] = Body(default_factory=dict),
            session: AsyncSession = Depends(session_dep),
        ) -> RespResult[list[Any]]:
            data = await self._service(session).get_roots()
            return RespResult.ok(data)

        @router.post("/getRoot", response_model=RespResult[Any])
        async def get_root(
            _req: dict[str, Any] = Body(default_factory=dict),
            session: AsyncSession = Depends(session_dep),
        ) -> RespResult[Any]:
            data = await self._service(session).get_root()
            return RespResult.ok(data)

        @router.post("/getTrees", response_model=RespResult[list[Any]])
        async def get_trees(
            req: TreeLevelRequest = Body(default_factory=TreeLevelRequest),
            session: AsyncSession = Depends(session_dep),
        ) -> RespResult[list[Any]]:
            data = await self._service(session).get_trees(level=req.level)
            return RespResult.ok(data)

        @router.post("/getTree", response_model=RespResult[Any])
        async def get_tree(
            req: TreeLevelRequest = Body(default_factory=TreeLevelRequest),
            session: AsyncSession = Depends(session_dep),
        ) -> RespResult[Any]:
            data = await self._service(session).get_tree(level=req.level)
            return RespResult.ok(data)

        @router.post("/getTreeById", response_model=RespResult[Any])
        async def get_tree_by_id(
            req: TreeByIdRequest,
            session: AsyncSession = Depends(session_dep),
        ) -> RespResult[Any]:
            data = await self._service(session).get_tree_by_id(req.id, level=req.level)
            return RespResult.ok(data)

        @router.post("/getAbsolutePath", response_model=RespResult[list[Any]])
        async def get_absolute_path(
            req: IdRequest,
            session: AsyncSession = Depends(session_dep),
        ) -> RespResult[list[Any]]:
            data = await self._service(session).get_absolute_path(req.id)
            return RespResult.ok(data)

        @router.post("/moveUp", response_model=RespResult[bool])
        async def move_up(
            req: IdRequest,
            session: AsyncSession = Depends(session_dep),
        ) -> RespResult[bool]:
            data = await self._service(session).move_up(req.id)
            return RespResult.ok(data, message="上移成功" if data else "已在最前")

        @router.post("/moveDown", response_model=RespResult[bool])
        async def move_down(
            req: IdRequest,
            session: AsyncSession = Depends(session_dep),
        ) -> RespResult[bool]:
            data = await self._service(session).move_down(req.id)
            return RespResult.ok(data, message="下移成功" if data else "已在最后")

        @router.post("/deleteTree", response_model=RespResult[int])
        async def delete_tree(
            req: IdRequest,
            session: AsyncSession = Depends(session_dep),
        ) -> RespResult[int]:
            count = await self._service(session).delete_tree(req.id)
            return RespResult.ok(count, message="删除节点及子节点成功")

        @router.post("/deleteTrees", response_model=RespResult[int])
        async def delete_trees(
            req: IdsRequest,
            session: AsyncSession = Depends(session_dep),
        ) -> RespResult[int]:
            count = await self._service(session).delete_trees(req.ids)
            return RespResult.ok(count, message="批量删除树节点成功")
