import re
from datetime import date, datetime
from decimal import Decimal
from typing import Any, Type

from sqlalchemy import String, Select, and_, asc, cast, desc, inspect, or_
from sqlalchemy.sql.elements import ColumnElement

from pymold.core.exceptions import BusinessException
from pymold.core.model import BasePO
from pymold.core.schema import OrderByItem, QueryBody, QueryCondition

_CAMEL_RE_1 = re.compile(r"(.)([A-Z][a-z]+)")
_CAMEL_RE_2 = re.compile(r"([a-z0-9])([A-Z])")


def camel_to_snake(name: str) -> str:
    s1 = _CAMEL_RE_1.sub(r"\1_\2", name)
    return _CAMEL_RE_2.sub(r"\1_\2", s1).lower()


def get_model_columns(model: Type[BasePO]) -> dict[str, Any]:
    mapper = inspect(model)
    return {col.key: getattr(model, col.key) for col in mapper.column_attrs}


def resolve_column(model: Type[BasePO], field_name: str):
    columns = get_model_columns(model)
    if field_name in columns:
        return columns[field_name]
    snake = camel_to_snake(field_name)
    if snake in columns:
        return columns[snake]
    raise BusinessException(f"不支持的字段名: {field_name}", code="INVALID_FIELD")


def coerce_value(column, value: Any) -> Any:
    if value is None:
        return None
    try:
        py_type = column.type.python_type
    except NotImplementedError:
        return value

    if isinstance(value, py_type):
        return value

    if isinstance(value, str):
        stripped = value.strip()
        if py_type is int:
            if stripped == "":
                return None
            return int(stripped)
        if py_type is float:
            if stripped == "":
                return None
            return float(stripped)
        if py_type is Decimal:
            if stripped == "":
                return None
            return Decimal(stripped)
        if py_type is bool:
            return stripped.lower() in ("1", "true", "yes")
        if py_type is datetime:
            if stripped == "":
                return None
            for fmt in ("%Y-%m-%d %H:%M:%S", "%Y-%m-%dT%H:%M:%S", "%Y-%m-%d"):
                try:
                    return datetime.strptime(stripped, fmt)
                except ValueError:
                    continue
            return datetime.fromisoformat(stripped)
        if py_type is date:
            if stripped == "":
                return None
            return date.fromisoformat(stripped[:10])

    if py_type is int and isinstance(value, (float, Decimal)):
        return int(value)
    return value


def _build_condition_expr(model: Type[BasePO], cond: QueryCondition) -> ColumnElement[bool] | None:
    col = resolve_column(model, cond.field)
    op = (cond.type or "eq").strip().lower()
    val = cond.value

    if op in ("isnull", "is_null"):
        return col.is_(None)
    if op in ("isnotnull", "is_not_null"):
        return col.is_not(None)

    if val is None or (isinstance(val, str) and val == "" and op not in ("eq", "ne", "neq")):
        return None

    if op == "eq":
        return col == coerce_value(col, val)
    if op in ("ne", "neq"):
        return col != coerce_value(col, val)
    if op == "gt":
        return col > coerce_value(col, val)
    if op in ("ge", "gte"):
        return col >= coerce_value(col, val)
    if op == "lt":
        return col < coerce_value(col, val)
    if op in ("le", "lte"):
        return col <= coerce_value(col, val)
    if op == "like":
        return cast(col, String).ilike(f"%{val}%")
    if op in ("llike", "startwith", "startswith"):
        return cast(col, String).ilike(f"{val}%")
    if op in ("rlike", "endwith", "endswith"):
        return cast(col, String).ilike(f"%{val}")
    if op == "in":
        items = val if isinstance(val, (list, tuple, set)) else [v.strip() for v in str(val).split(",") if v.strip()]
        if not items:
            return None
        return col.in_([coerce_value(col, item) for item in items])
    if op in ("notin", "not_in", "nin"):
        items = val if isinstance(val, (list, tuple, set)) else [v.strip() for v in str(val).split(",") if v.strip()]
        if not items:
            return None
        return col.not_in([coerce_value(col, item) for item in items])
    if op == "between":
        if not isinstance(val, (list, tuple)) or len(val) != 2:
            raise BusinessException(f"between 操作符需要两个边界值: {cond.field}", code="INVALID_QUERY")
        start, end = coerce_value(col, val[0]), coerce_value(col, val[1])
        return and_(col >= start, col <= end)

    raise BusinessException(f"不支持的查询操作符: {cond.type}", code="INVALID_OPERATOR")


def _parse_field_list(fields: list[str] | str | None) -> list[str]:
    if not fields:
        return []
    if isinstance(fields, str):
        return [item.strip() for item in fields.split(",") if item.strip()]
    return [str(item).strip() for item in fields if str(item).strip()]


def apply_query_body(
    stmt: Select,
    model: Type[BasePO],
    query_body: QueryBody | None,
    default_orders: list[Any] | None = None,
) -> Select:
    """Safely compile a QueryBody onto a SQLAlchemy Select statement."""
    if query_body is None:
        if default_orders:
            stmt = stmt.order_by(*default_orders)
        return stmt

    # 1. Dynamic filter conditions
    for cond in query_body.conditions:
        expr = _build_condition_expr(model, cond)
        if expr is not None:
            stmt = stmt.where(expr)

    # 2. Keyword OR search across keyword_fields
    if query_body.keyword is not None and str(query_body.keyword).strip() != "":
        kw = str(query_body.keyword).strip()
        kw_fields = _parse_field_list(query_body.keyword_fields)
        if kw_fields:
            or_clauses = []
            for field_name in kw_fields:
                try:
                    col = resolve_column(model, field_name)
                except BusinessException:
                    continue
                or_clauses.append(cast(col, String).ilike(f"%{kw}%"))
            if or_clauses:
                stmt = stmt.where(or_(*or_clauses))

    # 3. Order by
    order_clauses = []
    for item in query_body.order_by:
        if isinstance(item, str):
            text = item.strip()
            if not text:
                continue
            if text.startswith("-"):
                field_name, direction = text[1:], "desc"
            elif " " in text:
                parts = text.split()
                field_name = parts[0]
                direction = parts[1].lower() if len(parts) > 1 else "asc"
            else:
                field_name, direction = text, "asc"
            col = resolve_column(model, field_name)
            order_clauses.append(desc(col) if direction == "desc" else asc(col))
        elif isinstance(item, OrderByItem):
            col = resolve_column(model, item.field)
            order_clauses.append(desc(col) if item.normalized_order == "desc" else asc(col))

    if order_clauses:
        stmt = stmt.order_by(*order_clauses)
    elif default_orders:
        stmt = stmt.order_by(*default_orders)

    return stmt
