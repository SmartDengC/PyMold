from datetime import date, datetime
from typing import Any, Generic, Optional, TypeVar

from pydantic import BaseModel, ConfigDict, Field, field_serializer
from pydantic.alias_generators import to_camel

T = TypeVar("T")


class CamelModel(BaseModel):
    """Base Pydantic v2 schema accepting both camelCase and snake_case and outputting camelCase."""

    model_config = ConfigDict(
        alias_generator=to_camel,
        populate_by_name=True,
        from_attributes=True,
        extra="ignore",
    )


class BaseSchema(CamelModel):
    """Standard DTO schema corresponding to BasePO."""

    id: Optional[int] = None
    enable: Optional[int] = 1
    sequence: Optional[int] = 0
    remark: Optional[str] = ""
    create_time: Optional[datetime] = None
    update_time: Optional[datetime] = None
    create_user: Optional[str] = None
    update_user: Optional[str] = None
    deleted: Optional[int] = 0

    @field_serializer("create_time", "update_time")
    def serialize_datetime(self, value: Optional[datetime]) -> Optional[str]:
        if value is None:
            return None
        return value.strftime("%Y-%m-%d %H:%M:%S")


class BaseTreeSchema(BaseSchema):
    """Standard tree DTO schema corresponding to BaseTreePO."""

    parent_id: Optional[int] = 0
    tree_code: Optional[str] = ""
    children: list[Any] = Field(default_factory=list)


class RespResult(CamelModel, Generic[T]):
    """Unified RPC-style response envelope compatible with frontend invoke()."""

    code: str = "OK"
    message: str = "操作成功"
    data: Optional[T] = None

    @classmethod
    def ok(cls, data: Any = None, message: str = "操作成功") -> "RespResult[Any]":
        return cls(code="OK", message=message, data=data)

    @classmethod
    def fail(cls, message: str, code: str = "B0001", data: Any = None) -> "RespResult[Any]":
        return cls(code=code, message=message, data=data)


class ResultPage(CamelModel, Generic[T]):
    """Paginated query result matching frontend useTable expectations."""

    page_num: int = 1
    page_size: int = 20
    total_record: int = 0
    total_page: int = 0
    records: list[T] = Field(default_factory=list)


class SelectItem(CamelModel):
    """Dropdown option item."""

    label: str
    value: Any


class QueryCondition(CamelModel):
    """Single dynamic filter condition in QueryBody."""

    field: str
    type: str = "eq"
    value: Any = None


class OrderByItem(CamelModel):
    """Ordering descriptor supporting order/direction/type aliases."""

    field: str
    order: Optional[str] = None
    direction: Optional[str] = None
    type: Optional[str] = None

    @property
    def normalized_order(self) -> str:
        raw = (self.order or self.direction or self.type or "asc").strip().lower()
        return "desc" if raw == "desc" else "asc"


class PageBy(CamelModel):
    """Pagination parameters."""

    page_num: int = Field(default=1, ge=1)
    page_size: int = Field(default=20, ge=1, le=5000)


class QueryBody(CamelModel):
    """Dynamic query descriptor sent to /customQuery and /getSelectItemsByCustomQuery."""

    keyword: Optional[str] = None
    keyword_fields: Optional[list[str] | str] = None
    include_fields: Optional[list[str] | str] = None
    conditions: list[QueryCondition] = Field(default_factory=list)
    order_by: list[OrderByItem | str] = Field(default_factory=list)
    page_by: Optional[PageBy] = None


# ---- Standard RPC Request Envelopes ----


class ObjRequest(CamelModel):
    obj: dict[str, Any] = Field(default_factory=dict)


class ObjsRequest(CamelModel):
    objs: list[dict[str, Any]] = Field(default_factory=list)


class UpsertRequest(CamelModel):
    obj: dict[str, Any] = Field(default_factory=dict)
    unique_field: str
    unique_field_value: Any = None


class IdRequest(CamelModel):
    id: int


class IdsRequest(CamelModel):
    ids: list[int] = Field(default_factory=list)


class FieldRequest(CamelModel):
    field: str
    value: Any = None


class BatchFieldRequest(CamelModel):
    field: str
    values: list[Any] = Field(default_factory=list)


class CustomQueryRequest(CamelModel):
    query_body: Optional[QueryBody] = None


class SelectItemsRequest(CamelModel):
    label_field: str = "name"
    value_field: str = "id"


class SelectItemsByFieldRequest(SelectItemsRequest):
    field: str
    value: Any = None


class SelectItemsByObjRequest(SelectItemsRequest):
    obj: dict[str, Any] = Field(default_factory=dict)


class SelectItemsByCustomQueryRequest(SelectItemsRequest):
    query_body: Optional[QueryBody] = None


class ParentIdRequest(CamelModel):
    parent_id: int = 0


class TreeLevelRequest(CamelModel):
    level: Optional[int] = None


class TreeByIdRequest(CamelModel):
    id: int
    level: Optional[int] = None
