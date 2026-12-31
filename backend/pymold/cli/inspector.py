from typing import Any

import yaml
from sqlalchemy import inspect as sa_inspect
from sqlalchemy.engine import Connection
from sqlalchemy.ext.asyncio import create_async_engine

from pymold.cli.schema_loader import to_pascal
from pymold.core.model import STANDARD_BASE_COLUMNS, STANDARD_TREE_COLUMNS


def _sa_type_to_yaml_type(sa_type: Any) -> str:
    text = str(sa_type).upper()
    if "VARCHAR" in text or "CHARACTER VARYING" in text:
        length = getattr(sa_type, "length", None) or 128
        return f"varchar({length})"
    if "TEXT" in text or "CLOB" in text:
        return "text"
    if "BIGINT" in text:
        return "bigint"
    if "SMALLINT" in text:
        return "smallint"
    if "INT" in text:
        return "integer"
    if "NUMERIC" in text or "DECIMAL" in text:
        precision = getattr(sa_type, "precision", None) or 12
        scale = getattr(sa_type, "scale", None) or 2
        return f"numeric({precision},{scale})"
    if "DOUBLE" in text or "FLOAT" in text or "REAL" in text:
        return "double"
    if "BOOL" in text:
        return "boolean"
    if "TIMESTAMP" in text or "DATETIME" in text:
        return "timestamp"
    if "DATE" in text:
        return "date"
    if "JSON" in text:
        return "jsonb"
    return "varchar(128)"


def _inspect_sync(conn: Connection, table_name: str, schema: str | None = None) -> dict[str, Any]:
    inspector = sa_inspect(conn)
    if not inspector.has_table(table_name, schema=schema):
        raise ValueError(f"数据库中未找到表: {table_name}")

    columns = inspector.get_columns(table_name, schema=schema)
    indexes = inspector.get_indexes(table_name, schema=schema)
    unique_cols: set[str] = set()
    indexed_cols: set[str] = set()
    for idx in indexes:
        idx_cols = idx.get("column_names") or []
        if len(idx_cols) == 1 and idx_cols[0]:
            indexed_cols.add(idx_cols[0])
            if idx.get("unique"):
                unique_cols.add(idx_cols[0])

    try:
        table_comment = (inspector.get_table_comment(table_name, schema=schema) or {}).get("text") or ""
    except NotImplementedError:
        table_comment = ""

    col_names = {c["name"] for c in columns}
    is_tree = {"parent_id", "tree_code"}.issubset(col_names)
    base = "BaseTreePO" if is_tree else "BasePO"
    standard_cols = STANDARD_TREE_COLUMNS if is_tree else STANDARD_BASE_COLUMNS

    business_fields: list[dict[str, Any]] = []
    for col in columns:
        name = col["name"]
        if name in standard_cols:
            continue
        yaml_type = _sa_type_to_yaml_type(col["type"])
        comment = col.get("comment") or name
        entry: dict[str, Any] = {
            "name": name,
            "label": comment,
            "type": yaml_type,
            "required": not bool(col.get("nullable", True)),
        }
        if name in unique_cols:
            entry["unique"] = True
        elif name in indexed_cols:
            entry["index"] = True
        if col.get("default") is not None:
            default_val = str(col["default"]).strip()
            if default_val.startswith("'") and default_val.endswith("'"):
                default_val = default_val[1:-1]
            entry["default"] = default_val
        if comment and comment != name:
            entry["comment"] = comment
        business_fields.append(entry)

    clean_stem = table_name.removeprefix("t_")
    entity = to_pascal(clean_stem)
    field_names = [f["name"] for f in business_fields]

    return {
        "module": clean_stem,
        "title": table_comment or entity,
        "table_name": table_name,
        "entity": entity,
        "service_prefix": entity,
        "base": base,
        "comment": table_comment or entity,
        "fields": business_fields,
        "page": {
            "layout": "single",
            "route_path": f"/{clean_stem.replace('_', '-')}",
            "menu_title": table_comment or entity,
            "icon": "Grid",
            "order": 50,
            "keyword_fields": field_names[:2],
            "table_columns": field_names[:6] + ["create_time"],
            "form_fields": field_names + ["sequence", "remark"],
        },
    }


async def inspect_table_to_dict(
    table_name: str,
    database_url: str,
    schema: str | None = None,
) -> dict[str, Any]:
    engine = create_async_engine(database_url, future=True)
    try:
        async with engine.connect() as conn:
            return await conn.run_sync(_inspect_sync, table_name, schema)
    finally:
        await engine.dispose()


async def inspect_table_to_yaml(
    table_name: str,
    database_url: str,
    schema: str | None = None,
) -> str:
    data = await inspect_table_to_dict(table_name=table_name, database_url=database_url, schema=schema)
    return yaml.safe_dump(data, allow_unicode=True, sort_keys=False)
