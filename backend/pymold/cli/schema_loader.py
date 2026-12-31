from dataclasses import dataclass, field
from pathlib import Path
from typing import Any

import yaml

from pymold.core.model import STANDARD_BASE_COLUMNS, STANDARD_TREE_COLUMNS

FIELD_POOL_PATH = Path(__file__).resolve().parent / "field_pool.yaml"


def to_camel(snake: str) -> str:
    parts = snake.split("_")
    return parts[0] + "".join(p.capitalize() for p in parts[1:])


def to_pascal(name: str) -> str:
    if "_" not in name and "-" not in name and name and name[0].isupper():
        return name
    parts = name.replace("-", "_").split("_")
    return "".join(p.capitalize() for p in parts if p)


def load_field_pool(pool_path: Path | None = None) -> dict[str, dict[str, Any]]:
    path = pool_path or FIELD_POOL_PATH
    if not path.exists():
        return {}
    raw = yaml.safe_load(path.read_text(encoding="utf-8")) or {}
    return dict(raw.get("fields", {}))


@dataclass
class FieldSpec:
    name: str
    label: str
    type: str = "varchar(128)"
    required: bool = False
    unique: bool = False
    index: bool = False
    default: Any = None
    comment: str = ""
    component: str = "input"
    placeholder: str = ""
    options: list[dict[str, Any]] = field(default_factory=list)
    searchable: bool = False
    foreign_table: str | None = None
    display_field: str | None = None
    width: int | None = None
    min_width: int | None = None

    @property
    def camel_name(self) -> str:
        return to_camel(self.name)


@dataclass
class TableSpec:
    table_name: str
    entity: str
    service_prefix: str
    base: str = "BasePO"
    comment: str = ""
    fields: list[FieldSpec] = field(default_factory=list)
    extra_dto_fields: list[dict[str, Any]] = field(default_factory=list)
    keyword_fields: list[str] = field(default_factory=list)
    search_fields: list[str] = field(default_factory=list)
    table_columns: list[str] = field(default_factory=list)
    form_fields: list[str] = field(default_factory=list)
    label_field: str = "name"

    @property
    def is_tree(self) -> bool:
        return self.base == "BaseTreePO"


@dataclass
class ModuleSpec:
    module: str
    title: str
    layout: str  # single | lr | tb
    route_path: str
    menu_title: str
    icon: str
    order: int
    tables: list[TableSpec]
    page: dict[str, Any] = field(default_factory=dict)

    @property
    def primary(self) -> TableSpec:
        return self.tables[0]

    @property
    def secondary(self) -> TableSpec | None:
        return self.tables[1] if len(self.tables) > 1 else None


def _resolve_field(raw: dict[str, Any], pool: dict[str, dict[str, Any]]) -> FieldSpec:
    merged: dict[str, Any] = {}
    ref_key = raw.get("ref")
    if ref_key:
        if ref_key not in pool:
            raise ValueError(f"字段池中未找到预设字段: ref={ref_key}")
        merged.update(pool[ref_key])
    merged.update({k: v for k, v in raw.items() if k != "ref"})

    name = merged.get("name")
    if not name:
        raise ValueError(f"字段定义缺少 name: {raw}")
    label = merged.get("label") or name
    ftype = str(merged.get("type") or "varchar(128)")
    component = merged.get("component") or _infer_component(ftype, merged.get("options"))
    placeholder = merged.get("placeholder") or (
        f"请选择{label}" if component in ("select", "datePicker", "treeSelect") else f"请输入{label}"
    )

    return FieldSpec(
        name=name,
        label=label,
        type=ftype,
        required=bool(merged.get("required", False)),
        unique=bool(merged.get("unique", False)),
        index=bool(merged.get("index", False) or merged.get("unique", False)),
        default=merged.get("default"),
        comment=str(merged.get("comment") or label),
        component=component,
        placeholder=placeholder,
        options=list(merged.get("options") or []),
        searchable=bool(merged.get("searchable", False)),
        foreign_table=merged.get("foreign_table"),
        display_field=merged.get("display_field"),
        width=merged.get("width"),
        min_width=merged.get("min_width"),
    )


def _infer_component(sql_type: str, options: Any = None) -> str:
    if options:
        return "select"
    lower = sql_type.lower()
    if lower.startswith(("int", "bigint", "smallint", "numeric", "decimal", "float", "double")):
        return "inputNumber"
    if lower == "date":
        return "datePicker"
    if lower.startswith("timestamp") or lower == "datetime":
        return "datePicker"
    if lower == "text":
        return "textarea"
    if lower in ("bool", "boolean"):
        return "switch"
    return "input"


def _parse_table(raw: dict[str, Any], pool: dict[str, dict[str, Any]], default_page: dict[str, Any]) -> TableSpec:
    table_name = raw["table_name"]
    entity = raw.get("entity") or to_pascal(table_name.removeprefix("t_"))
    service_prefix = raw.get("service_prefix") or entity
    base = raw.get("base") or "BasePO"
    if base not in ("BasePO", "BaseTreePO"):
        raise ValueError(f"不支持的基类 {base}，仅允许 BasePO 或 BaseTreePO")

    reserved = STANDARD_TREE_COLUMNS if base == "BaseTreePO" else STANDARD_BASE_COLUMNS
    fields: list[FieldSpec] = []
    for raw_field in raw.get("fields", []):
        spec = _resolve_field(raw_field, pool)
        if spec.name in reserved:
            raise ValueError(f"表 {table_name} 的业务字段 `{spec.name}` 与 {base} 标准列冲突，请移除")
        fields.append(spec)

    field_names = [f.name for f in fields]
    kw_fields = list(raw.get("keyword_fields") or default_page.get("keyword_fields") or [
        f.name for f in fields if f.searchable or f.name in ("code", "name")
    ][:3])
    search_fields = list(raw.get("search_fields") or default_page.get("search_fields") or [
        f.name for f in fields if f.component == "select"
    ][:2])
    table_columns = list(raw.get("table_columns") or default_page.get("table_columns") or field_names[:6] + ["create_time"])
    form_fields = list(raw.get("form_fields") or default_page.get("form_fields") or field_names + ["sequence", "remark"])

    return TableSpec(
        table_name=table_name,
        entity=entity,
        service_prefix=service_prefix,
        base=base,
        comment=str(raw.get("comment") or entity),
        fields=fields,
        extra_dto_fields=list(raw.get("extra_dto_fields") or []),
        keyword_fields=kw_fields,
        search_fields=search_fields,
        table_columns=table_columns,
        form_fields=form_fields,
        label_field=str(raw.get("label_field") or ("name" if "name" in field_names else (field_names[0] if field_names else "id"))),
    )


def load_module_spec(yaml_path: str | Path, pool_path: Path | None = None) -> ModuleSpec:
    path = Path(yaml_path)
    raw = yaml.safe_load(path.read_text(encoding="utf-8"))
    if not isinstance(raw, dict):
        raise ValueError(f"YAML 文件格式不正确: {path}")

    pool = load_field_pool(pool_path)
    page = dict(raw.get("page") or {})
    layout = str(page.get("layout") or raw.get("layout") or "single").lower()
    if layout not in ("single", "lr", "tb"):
        raise ValueError(f"不支持的页面布局: {layout}，仅支持 single | lr | tb")

    module = str(raw.get("module") or path.stem)
    title = str(raw.get("title") or page.get("menu_title") or to_pascal(module))

    tables: list[TableSpec] = []
    if "primary" in raw:
        tables.append(_parse_table(raw["primary"], pool, {}))
        if "secondary" in raw:
            tables.append(_parse_table(raw["secondary"], pool, {}))
    elif "tables" in raw and isinstance(raw["tables"], list):
        for tbl in raw["tables"]:
            tables.append(_parse_table(tbl, pool, {}))
    else:
        tables.append(_parse_table(raw, pool, page))

    if layout in ("lr", "tb") and len(tables) < 2:
        raise ValueError(f"布局 `{layout}` 需要配置 primary 和 secondary 两张表")

    route_path = str(page.get("route_path") or f"/{module.replace('_', '-')}")
    menu_title = str(page.get("menu_title") or title)
    icon = str(page.get("icon") or "Grid")
    order = int(page.get("order") or 50)

    return ModuleSpec(
        module=module,
        title=title,
        layout=layout,
        route_path=route_path,
        menu_title=menu_title,
        icon=icon,
        order=order,
        tables=tables,
        page=page,
    )
