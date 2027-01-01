import json
import re
from pathlib import Path
from typing import Any

from jinja2 import Environment, FileSystemLoader

from pymold.cli.schema_loader import FieldSpec, ModuleSpec, TableSpec, load_module_spec, to_camel

TEMPLATES_DIR = Path(__file__).resolve().parent / "templates"
_VARCHAR_RE = re.compile(r"^varchar\((\d+)\)$", re.IGNORECASE)
_NUMERIC_RE = re.compile(r"^(?:numeric|decimal)\((\d+)\s*,\s*(\d+)\)$", re.IGNORECASE)


def _sa_column_info(f: FieldSpec) -> dict[str, Any]:
    t = f.type.strip().lower()
    sa_type = "String(128)"
    py_type = "str"
    sa_imports: set[str] = set()
    py_imports: set[str] = set()

    m_vc = _VARCHAR_RE.match(t)
    m_num = _NUMERIC_RE.match(t)
    if m_vc:
        sa_type = f"String({m_vc.group(1)})"
        py_type = "str"
        sa_imports.add("String")
    elif m_num:
        sa_type = f"Numeric({m_num.group(1)}, {m_num.group(2)})"
        py_type = "Decimal"
        sa_imports.add("Numeric")
        py_imports.add("from decimal import Decimal")
    elif t == "text":
        sa_type = "Text"
        py_type = "str"
        sa_imports.add("Text")
    elif t == "bigint":
        sa_type = "PrimaryKeyType"
        py_type = "int"
    elif t in ("int", "integer"):
        sa_type = "Integer"
        py_type = "int"
        sa_imports.add("Integer")
    elif t == "smallint":
        sa_type = "SmallInteger"
        py_type = "int"
        sa_imports.add("SmallInteger")
    elif t in ("float", "double"):
        sa_type = "Float"
        py_type = "float"
        sa_imports.add("Float")
    elif t in ("bool", "boolean"):
        sa_type = "Boolean"
        py_type = "bool"
        sa_imports.add("Boolean")
    elif t == "date":
        sa_type = "Date"
        py_type = "date"
        sa_imports.add("Date")
        py_imports.add("from datetime import date")
    elif t in ("datetime", "timestamp"):
        sa_type = "DateTime"
        py_type = "datetime"
        sa_imports.add("DateTime")
        py_imports.add("from datetime import datetime")
    else:
        sa_type = "String(128)"
        py_type = "str"
        sa_imports.add("String")

    nullable = not f.required
    mapped_type = f"Optional[{py_type}]" if nullable else py_type
    default_repr = None
    if f.default is not None:
        if py_type == "Decimal":
            default_repr = f'Decimal("{f.default}")'
        elif py_type == "int":
            default_repr = str(int(f.default))
        elif py_type == "float":
            default_repr = str(float(f.default))
        elif py_type == "bool":
            default_repr = "True" if bool(f.default) else "False"
        else:
            default_repr = repr(str(f.default))

    return {
        "field": f,
        "sa_type": sa_type,
        "py_type": py_type,
        "mapped_type": mapped_type,
        "nullable": nullable,
        "default_repr": default_repr,
        "sa_imports": sa_imports,
        "py_imports": py_imports,
    }


def _build_frontend_table_context(table: TableSpec, foreign_key: str | None = None) -> dict[str, Any]:
    field_map = {f.name: f for f in table.fields}
    standard_meta = {
        "id": {"label": "ID", "width": 80},
        "enable": {"label": "启用状态", "width": 95},
        "sequence": {"label": "排序号", "width": 90, "component": "inputNumber", "default": 0},
        "remark": {"label": "备注", "min_width": 160, "component": "textarea", "default": ""},
        "create_time": {"label": "创建时间", "width": 172},
        "update_time": {"label": "更新时间", "width": 172},
        "create_user": {"label": "创建人", "width": 130},
        "update_user": {"label": "更新人", "width": 130},
    }
    extra_map = {item["name"]: item for item in table.extra_dto_fields}

    # Build table columns config
    columns: list[dict[str, Any]] = []
    for col_name in table.table_columns:
        camel = to_camel(col_name)
        if col_name in field_map:
            f = field_map[col_name]
            col_cfg: dict[str, Any] = {
                "key": camel,
                "title": f.label,
                "minWidth": f.min_width or (140 if f.name in ("name", "spec", "description") else 115),
            }
            if f.width:
                col_cfg["width"] = f.width
            if f.options:
                col_cfg["options"] = f.options
            columns.append(col_cfg)
        elif col_name in extra_map:
            extra = extra_map[col_name]
            columns.append(
                {
                    "key": camel,
                    "title": extra.get("label", col_name),
                    "minWidth": extra.get("min_width", 130),
                }
            )
        elif col_name in standard_meta:
            meta = standard_meta[col_name]
            col_cfg = {"key": camel, "title": meta["label"]}
            if "width" in meta:
                col_cfg["width"] = meta["width"]
            if "min_width" in meta:
                col_cfg["minWidth"] = meta["min_width"]
            columns.append(col_cfg)

    # Build search config
    search_items: list[dict[str, Any]] = []
    if table.keyword_fields:
        kw_labels = [field_map[k].label for k in table.keyword_fields if k in field_map]
        search_items.append(
            {
                "key": "keyword",
                "type": "input",
                "placeholder": f"搜索{' / '.join(kw_labels) if kw_labels else '关键字'}",
                "keywordFields": [to_camel(k) for k in table.keyword_fields],
            }
        )
    for sf in table.search_fields:
        if sf not in field_map:
            continue
        f = field_map[sf]
        item: dict[str, Any] = {
            "key": f.camel_name,
            "type": f.component,
            "label": f.label,
            "placeholder": f.placeholder,
        }
        if f.options:
            item["options"] = f.options
        search_items.append(item)

    # Build form config, default data, and validation rules
    form_items: list[dict[str, Any]] = []
    default_data: dict[str, Any] = {}
    unique_fields: list[dict[str, str]] = []
    required_fields: list[dict[str, str]] = []

    for fname in table.form_fields:
        if foreign_key and fname == foreign_key:
            default_data[to_camel(fname)] = None
            continue
        if fname in field_map:
            f = field_map[fname]
            item = {
                "key": f.camel_name,
                "label": f.label,
                "type": f.component,
                "placeholder": f.placeholder,
                "required": f.required,
                "unique": f.unique,
            }
            if f.options:
                item["options"] = f.options
            if f.component == "inputNumber":
                item["attrs"] = {"min": 0, "precision": 2 if "numeric" in f.type.lower() or "decimal" in f.type.lower() else 0}
            form_items.append(item)
            if f.default is not None:
                default_data[f.camel_name] = f.default
            elif f.component == "inputNumber":
                default_data[f.camel_name] = 0
            else:
                default_data[f.camel_name] = ""
            if f.required:
                required_fields.append({"key": f.camel_name, "label": f.label, "component": f.component})
            if f.unique:
                unique_fields.append({"key": f.camel_name, "label": f.label})
        elif fname in standard_meta:
            meta = standard_meta[fname]
            camel = to_camel(fname)
            form_items.append(
                {
                    "key": camel,
                    "label": meta["label"],
                    "type": meta.get("component", "input"),
                    "placeholder": f"请输入{meta['label']}",
                    "required": False,
                    "unique": False,
                }
            )
            default_data[camel] = meta.get("default", "")

    return {
        "table": table,
        "columns_json": json.dumps(columns, ensure_ascii=False, indent=2),
        "search_items_json": json.dumps(search_items, ensure_ascii=False, indent=2),
        "keyword_fields_json": json.dumps([to_camel(k) for k in table.keyword_fields], ensure_ascii=False),
        "form_items_json": json.dumps(form_items, ensure_ascii=False, indent=2),
        "default_data_json": json.dumps(default_data, ensure_ascii=False, indent=2),
        "required_fields": required_fields,
        "unique_fields": unique_fields,
    }


def generate_module(
    yaml_path: str | Path,
    backend_root: Path | None = None,
    frontend_root: Path | None = None,
    generate_backend: bool = True,
    generate_frontend: bool = True,
    package_prefix: str = "pymold.modules",
    ui_package: str = "pymold-ui",
) -> list[Path]:
    """Generate backend module files and frontend view + route files from a YAML spec."""
    spec: ModuleSpec = load_module_spec(yaml_path)

    repo_root = Path(__file__).resolve().parents[3]
    b_root = backend_root or (repo_root / "backend")
    f_root = frontend_root or (repo_root / "frontend")
    clean_pkg_prefix = package_prefix.strip().strip(".") or "pymold.modules"
    clean_ui_pkg = ui_package.strip() or "pymold-ui"

    env = Environment(
        loader=FileSystemLoader(str(TEMPLATES_DIR)),
        trim_blocks=True,
        lstrip_blocks=True,
        keep_trailing_newline=True,
    )

    generated_files: list[Path] = []

    # Prepare backend template context
    table_contexts: list[dict[str, Any]] = []
    sa_imports: set[str] = set()
    py_imports: set[str] = set()
    uses_base_po = False
    uses_tree_po = False
    uses_pk_type = False

    for table in spec.tables:
        if table.is_tree:
            uses_tree_po = True
        else:
            uses_base_po = True
        col_infos = []
        for f in table.fields:
            info = _sa_column_info(f)
            sa_imports.update(info["sa_imports"])
            py_imports.update(info["py_imports"])
            if info["sa_type"] == "PrimaryKeyType":
                uses_pk_type = True
            col_infos.append(info)
        table_contexts.append({"table": table, "columns": col_infos})

    foreign_key = spec.page.get("foreign_key")
    foreign_key_camel = to_camel(foreign_key) if foreign_key else None
    display_field = spec.page.get("display_field")
    aside_label_field = spec.page.get("aside_label_field") or spec.primary.label_field

    ctx = {
        "spec": spec,
        "table_contexts": table_contexts,
        "sa_imports": sorted(sa_imports),
        "py_imports": sorted(py_imports),
        "uses_base_po": uses_base_po,
        "uses_tree_po": uses_tree_po,
        "uses_pk_type": uses_pk_type,
        "foreign_key": foreign_key,
        "foreign_key_camel": foreign_key_camel,
        "display_field": display_field,
        "aside_label_field": aside_label_field,
        "aside_label_field_camel": to_camel(aside_label_field),
        "package_prefix": clean_pkg_prefix,
        "ui_package": clean_ui_pkg,
    }

    if generate_backend:
        mod_dir = b_root.joinpath(*clean_pkg_prefix.split("."), spec.module)
        mod_dir.mkdir(parents=True, exist_ok=True)
        for fname in ("__init__.py", "model.py", "schema.py", "service.py", "controller.py"):
            tmpl = env.get_template(f"backend/{fname}.j2")
            out_path = mod_dir / fname
            out_path.write_text(tmpl.render(**ctx), encoding="utf-8")
            generated_files.append(out_path)

    if generate_frontend:
        view_dir = f_root / "src" / "views" / spec.module
        router_dir = f_root / "src" / "router" / "modules"
        view_dir.mkdir(parents=True, exist_ok=True)
        router_dir.mkdir(parents=True, exist_ok=True)

        fe_ctx = {
            **ctx,
            "primary_fe": _build_frontend_table_context(spec.primary),
            "secondary_fe": _build_frontend_table_context(spec.secondary, foreign_key=foreign_key)
            if spec.secondary
            else None,
        }

        layout_template = {
            "single": "frontend/single_page.vue.j2",
            "lr": "frontend/lr_page.vue.j2",
            "tb": "frontend/tb_page.vue.j2",
        }[spec.layout]

        vue_out = view_dir / "index.vue"
        vue_out.write_text(env.get_template(layout_template).render(**fe_ctx), encoding="utf-8")
        generated_files.append(vue_out)

        router_out = router_dir / f"{spec.module}.js"
        router_out.write_text(env.get_template("frontend/router.js.j2").render(**fe_ctx), encoding="utf-8")
        generated_files.append(router_out)

    return generated_files
