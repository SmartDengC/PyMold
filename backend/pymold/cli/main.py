import asyncio
from pathlib import Path
from typing import Optional

import typer

from pymold.cli.ddl import apply_ddl, generate_ddl
from pymold.cli.generator import generate_module
from pymold.cli.inspector import inspect_table_to_yaml
from pymold.config import get_settings

app = typer.Typer(
    name="pymold",
    help="PyMold CLI: 标准表 DDL 生成、数据库逆向与前后端模块代码生成器",
    no_args_is_help=True,
)


@app.command("ddl")
def cmd_ddl(
    yaml_path: Path = typer.Argument(..., exists=True, help="YAML 表结构定义文件路径"),
    dialect: str = typer.Option("postgresql", "--dialect", "-d", help="SQL 方言: postgresql | sqlite"),
    apply: bool = typer.Option(False, "--apply", help="直接连接数据库执行建表语句"),
    db_url: Optional[str] = typer.Option(None, "--db-url", help="覆盖数据库连接 URL"),
    output: Optional[Path] = typer.Option(None, "--output", "-o", help="将 DDL 输出保存到 SQL 文件"),
) -> None:
    """根据标准表 YAML（+字段池）生成 PostgreSQL / SQLite DDL，可选直接执行建表。"""
    sql = generate_ddl(yaml_path, dialect=dialect)
    if output:
        output.parent.mkdir(parents=True, exist_ok=True)
        output.write_text(sql, encoding="utf-8")
        typer.secho(f"DDL 已写入: {output}", fg=typer.colors.GREEN)
    else:
        typer.echo(sql)

    if apply:
        target_url = db_url or get_settings().database_url
        executed = asyncio.run(apply_ddl(yaml_path, database_url=target_url, dialect=dialect))
        typer.secho(f"已在数据库执行 {len(executed)} 条 DDL 语句。", fg=typer.colors.GREEN)


@app.command("inspect")
def cmd_inspect(
    table: str = typer.Option(..., "--table", "-t", help="要逆向读取的数据库表名"),
    db_url: Optional[str] = typer.Option(None, "--db-url", help="数据库连接 URL（默认取 DATABASE_URL）"),
    schema: Optional[str] = typer.Option(None, "--schema", help="PostgreSQL schema 名称（可选）"),
    output: Optional[Path] = typer.Option(None, "--output", "-o", help="输出 YAML 文件路径"),
) -> None:
    """逆向读取已有数据库表结构，自动剥离 BasePO/BaseTreePO 标准列并输出 PyMold YAML。"""
    target_url = db_url or get_settings().database_url
    yaml_text = asyncio.run(inspect_table_to_yaml(table_name=table, database_url=target_url, schema=schema))
    if output:
        output.parent.mkdir(parents=True, exist_ok=True)
        output.write_text(yaml_text, encoding="utf-8")
        typer.secho(f"已逆向生成标准 YAML: {output}", fg=typer.colors.GREEN)
    else:
        typer.echo(yaml_text)


@app.command("gen")
def cmd_gen(
    yaml_path: Path = typer.Argument(..., exists=True, help="YAML 表结构与页面布局定义路径"),
    backend_only: bool = typer.Option(False, "--backend-only", help="仅生成后端模块代码"),
    frontend_only: bool = typer.Option(False, "--frontend-only", help="仅生成前端页面与路由"),
    backend_root: Optional[Path] = typer.Option(None, "--backend-root", help="自定义后端根目录"),
    frontend_root: Optional[Path] = typer.Option(None, "--frontend-root", help="自定义前端根目录"),
    package_prefix: str = typer.Option("pymold.modules", "--package", help="后端模块 Python 包前缀（如 app.modules）"),
    ui_package: str = typer.Option("pymold-ui", "--ui-package", help="前端组件库包名（如 pymold-ui）"),
) -> None:
    """一键生成后端模块（model/schema/service/controller）与前端页面及自动挂载路由。"""
    files = generate_module(
        yaml_path=yaml_path,
        backend_root=backend_root,
        frontend_root=frontend_root,
        generate_backend=not frontend_only,
        generate_frontend=not backend_only,
        package_prefix=package_prefix,
        ui_package=ui_package,
    )
    typer.secho(f"代码生成完成，共写入 {len(files)} 个文件:", fg=typer.colors.GREEN)
    for f in files:
        typer.echo(f"  - {f}")


@app.command("init-db")
def cmd_init_db(
    db_url: Optional[str] = typer.Option(None, "--db-url", help="覆盖数据库连接 URL"),
    seed: bool = typer.Option(True, "--seed/--no-seed", help="空库时写入内置演示数据"),
) -> None:
    """创建全部已注册模块的数据库表，并可选初始化演示数据。"""
    from pymold.app import discover_and_register_modules
    from pymold.core.model import Base
    from pymold.db import db_manager
    from fastapi import FastAPI

    discover_and_register_modules(FastAPI())
    target_url = db_url or get_settings().database_url

    async def _run() -> None:
        db_manager.init(database_url=target_url, use_null_pool=True)
        try:
            async with db_manager.engine.begin() as conn:
                await conn.run_sync(Base.metadata.create_all)
            if seed:
                from pymold.seed import seed_demo_data

                async with db_manager.session_factory() as session:
                    await seed_demo_data(session)
                    await session.commit()
        finally:
            await db_manager.dispose()

    asyncio.run(_run())
    typer.secho("数据库表初始化完成" + ("（已写入演示数据）" if seed else "") + "。", fg=typer.colors.GREEN)


if __name__ == "__main__":
    app()
