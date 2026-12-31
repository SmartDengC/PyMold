# PyMold (`pymold`)

> 基于标准表驱动的 **Python (FastAPI + SQLAlchemy 2.0 Async + PostgreSQL) + Vue 3 (Element Plus + Pinia + UnoCSS)** 全栈模板框架 MVP。

PyMold 聚焦企业中后台最高频、最实用的核心闭环——去掉重度 DDD 概念包袱，围绕**标准表结构 + 通用父类服务/控制器 + 三类配置驱动页面模板 + CLI 一键生成**构建端到端研发体验：

1. **标准表与字段池驱动建表**：所有业务表统一继承 `BasePO`（审计列 + 逻辑删除）或 `BaseTreePO`（追加 `parent_id` 与 3 位编码 `tree_code`）。支持用 YAML + 标准字段池正向生成标准 PostgreSQL DDL（含 `COMMENT ON` 与部分唯一索引），也支持从已有数据库逆向 `inspect` 生成 YAML。
2. **后端通用父类与统一 RPC 协议**：提供 `BaseRepository`/`BaseTreeRepository`、`BaseService`/`BaseTreeService`（含 `decorate`、`delete_sync`、`save_data` 三大核心扩展点）、`BaseController`/`BaseTreeController`，100% 兼容前端 `invoke(service, method, params)` POST RPC 协议。
3. **全新现代样式的 Vue 3 前端基座与三大母版**：内置 **单表 (`SinglePage`)**、**左树右表/左表右表 (`LrPage`)**、**上下主子表 (`TbPage`)** 页面母版；前端主路由通过 `import.meta.glob('./modules/*.js', { eager: true })` 自动挂载，实现**一键 `pymold gen` 后零手改即可访问**。

---

## 目录结构

```text
pymold/
├── README.md
├── AGENTS.md                       # 给 AI Agent 的开发与模板生成规范
├── schemas/                        # 标准表结构与页面布局 YAML 定义（含 3 组内置活示例）
│   ├── material_dict.yaml          # 单表：物料标准字典 (SinglePage)
│   ├── device_ledger.yaml          # 左树右表：设备分类树 + 设备台账 (LrPage)
│   └── process_route.yaml          # 上下主子表：工艺路线 + 工序明细 (TbPage)
├── backend/                        # Python FastAPI 后端与 pymold CLI
│   ├── pyproject.toml
│   ├── .env.example
│   ├── alembic.ini & alembic/      # Alembic 异步迁移配置
│   ├── pymold/
│   │   ├── config.py / db.py / context.py / app.py / seed.py
│   │   ├── core/                   # BasePO/BaseTreePO, CamelModel, QueryBuilder, BaseRepository/Service/Controller
│   │   ├── cli/                    # pymold CLI (ddl / inspect / gen / init-db) + field_pool.yaml + Jinja2 模板
│   │   └── modules/                # 由 pymold gen 生成并自动挂载的业务模块
│   └── tests/                      # pytest 全量单元测试与集成测试
└── frontend/                       # Vue 3 + Vite + Element Plus + Pinia + UnoCSS 全新视觉基座
    ├── package.json
    ├── vite.config.js              # /api 代理转发至 FastAPI 后端
    └── src/
        ├── utils/request.js        # Axios 封装（X-Comm-Data 审计上下文注入、防重取消）
        ├── api/base.js             # invoke(service, method, params, msg) 核心调用层
        ├── hooks/                  # useCustom.js (useTable/useModalForm/useAside/useSelect), useRule.js (useValidateUnique)
        ├── components/             # MoldForm / MoldTable / MoldDialog / MoldTreeAside
        ├── templates/              # SinglePage / LrPage / TbPage 三大母版
        ├── layout/                 # 现代中后台侧栏 + 顶栏工作台外壳
        ├── router/                 # 自动扫描 modules/*.js
        └── views/                  # 概览页 + 生成器产出的 3 组可交互示例页
```

---

## 快速启动

### 1. 启动后端（FastAPI）

默认配置面向 **PostgreSQL (`postgresql+asyncpg://...`)**；本地无 PG 实例时可直接切换为 `sqlite+aiosqlite:///./pymold_demo.db` 开箱体验：

```bash
cd backend
uv venv --python 3.12 .venv
source .venv/bin/activate
uv pip install -e ".[dev]"

# 方式 A：使用本地 SQLite 一键开箱体验（自动建表 + 写入 3 组示例演示数据）
DATABASE_URL=sqlite+aiosqlite:///./pymold_demo.db uvicorn pymold.app:app --reload --port 8000

# 方式 B：使用 PostgreSQL（先复制并编辑 .env 中的 DATABASE_URL）
cp .env.example .env
pymold init-db
uvicorn pymold.app:app --reload --port 8000
```

后端健康检查与接口文档：
- 健康检查：`http://127.0.0.1:8000/health`
- Swagger API 文档：`http://127.0.0.1:8000/docs`

### 2. 启动前端（Vue 3 + Vite）

```bash
cd frontend
npm install
npm run dev
```

打开浏览器访问 `http://localhost:5173`，即可体验：
- **工作台概览** (`/overview`)：查看后端挂载服务状态与三类模板入口；顶栏可随时切换操作人（`CommData`），新建/编辑数据会自动写入 `createUser` / `updateUser`。
- **单表模板** (`/material-dict`)：物料标准字典管理（关键字搜索、下拉筛选、分页、新增编辑弹窗、编码唯一性异步校验）。
- **左树右表模板** (`/device-ledger`)：设备分类树（新增根/子节点、上下移、编辑、级联删树）+ 设备台账列表（后端 `decorate` 批量填充 `categoryName`）。
- **上下主子表模板** (`/process-route`)：工艺路线主表 + 工序明细子表（主表行联动刷新子表、删除主表自动触发 `delete_sync` 事务级联软删子表）。

---

## YAML 表定义与 `pymold` CLI 工作流

### 1. 标准字段池（`backend/pymold/cli/field_pool.yaml`）

在 YAML 中通过 `ref` 复用企业标准字段（如 `code`、`name`、`status`、`batch_code`、`version`、`owner_name`、`description`、`effective_date`），并可按需覆盖 `label`、`unique`、`placeholder` 等属性：

```yaml
fields:
  - ref: code
    label: 物料编码
    unique: true
  - ref: name
    label: 物料名称
  - ref: status
```

### 2. 正向生成 PostgreSQL DDL 与直接建表

```bash
# 输出标准 PostgreSQL DDL（含 BasePO/BaseTreePO 标准列、WHERE deleted = 0 唯一索引与 COMMENT ON）
pymold ddl schemas/material_dict.yaml --dialect postgresql

# 输出到 SQL 文件
pymold ddl schemas/device_ledger.yaml -d postgresql -o device_ledger.sql

# 直接在目标数据库中执行建表
pymold ddl schemas/material_dict.yaml --dialect sqlite --db-url sqlite+aiosqlite:///./pymold_demo.db --apply
```

### 3. 从数据库逆向生成标准 YAML

自动识别表是否包含 `parent_id` / `tree_code`（判断 `BaseTreePO` 还是 `BasePO`），并剥离标准审计列：

```bash
pymold inspect --table t_device_category --db-url sqlite+aiosqlite:///./pymold_demo.db -o schemas/inspected_category.yaml
```

### 4. 一键生成前后端全套代码与路由

```bash
# 根据 YAML 的 page.layout (single | lr | tb) 一键生成后端模块 + 前端页面 + 自动挂载路由
pymold gen schemas/material_dict.yaml

# 仅生成后端或仅生成前端
pymold gen schemas/material_dict.yaml --backend-only
pymold gen schemas/material_dict.yaml --frontend-only
```

生成完成后：
- 后端 `pymold/app.py` 会自动扫描挂载 `pymold/modules/<module>/controller.py`；
- 前端 `src/router/index.js` 会自动扫描挂载 `src/router/modules/<module>.js` 并在侧边栏出现菜单项，**零手改即可访问**。

---

## 后端通用协议与扩展点速览

- **响应统一格式**：`{ "code": "OK", "message": "操作成功", "data": ... }`
- **字段命名**：入参同时兼容 `camelCase` 与 `snake_case`，出参统一 `camelCase`，时间统一输出 `YYYY-MM-DD HH:mm:ss`。
- **通用接口前缀**：`POST /{ServicePrefix}/{method}`
  - `BaseController`：`test`, `saveData`, `upsertData`, `saveBatchData`, `delete`, `deleteBatch`, `deleteObjs`, `deleteByQueryObj`, `deleteByField`, `deleteBatchByField`, `getById`, `getByIds`, `getAll`, `getByField`, `getBatchByField`, `getByObj`, `customQuery`, `getSelectItems`, `getSelectItemsByField`, `getSelectItemsByObj`, `getSelectItemsByCustomQuery`, `countByObj`, `countByField`, `exist`。
  - `BaseTreeController`（继承全部基础接口并追加）：`testTree`, `getChildren`, `getRoots`, `getRoot`, `getTrees`, `getTree`, `getTreeById`, `getAbsolutePath`, `moveUp`, `moveDown`, `deleteTree`, `deleteTrees`。
- **Service 三大核心扩展钩子**：
  - `decorate(objs)`：查询返回前批量装饰关联字段，配合 `get_identity_map_by_ids()` 避免 N+1 查询。
  - `delete_sync(objs)`：删除主记录前在同一数据库事务内执行级联逻辑删除或前置约束校验。
  - `save_data(obj)`：新增/修改统一入口，可覆写增加业务校验或后置逻辑。

---

## 测试与构建验证

```bash
# 后端全量自动化测试
cd backend && .venv/bin/pytest -v

# 前端生产构建验证
cd frontend && npm run build
```
