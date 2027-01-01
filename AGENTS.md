# AGENTS.md — PyMold 开发与代码生成规范

本文件供 AI Agent 在维护或扩展 PyMold 项目时遵循。

## 1. 核心架构原则

- **表驱动优先，杜绝过度抽象**：不引入重度 DDD 聚合根/领域事件/值对象等样板概念。标准分层为：`Model (BasePO/BaseTreePO)` → `Schema (CamelModel)` → `Repository` → `Service` → `Controller`。
- **标准表列强约束**：
  - 普通表必须继承 `BasePO`（`id`, `enable`, `sequence`, `remark`, `create_time`, `update_time`, `create_user`, `update_user`, `deleted`）。
  - 树形表必须继承 `BaseTreePO`（额外包含 `parent_id`, `tree_code`）。
  - 业务 YAML 中不得重复声明上述标准列（`schema_loader.py` 会主动拦截冲突）。
  - 主键与外键 ID 类型统一使用 `PrimaryKeyType`（PostgreSQL 为 `BIGINT`，SQLite 为 `INTEGER` 以兼容 `AUTOINCREMENT`），并保证 ID 在 JS 安全整数范围（`< 2^53 - 1`）内。
- **逻辑删除一致性**：所有读查询必须通过 `BaseRepository` 过滤 `deleted == 0`；唯一性索引在 DDL 中使用局部唯一索引 `WHERE deleted = 0`，业务唯一性校验统一走 `POST /{Service}/exist`。

## 2. 新增业务模块的标准步骤（优先用 CLI）

1. 在 `schemas/<module>.yaml` 编写标准表与页面定义：
   - 优先使用 `ref: <key>` 复用 `backend/pymold/cli/field_pool.yaml` 中的字段。
   - 根据页面形态指定 `page.layout`：`single`（单表）、`lr`（左树/左表 + 右表）、`tb`（上下主子表）。
2. 生成 PostgreSQL DDL 检查表设计：
   ```bash
   cd backend && .venv/bin/pymold ddl ../schemas/<module>.yaml --dialect postgresql
   ```
3. 一键生成前后端代码与路由：
   ```bash
   cd backend && .venv/bin/pymold gen ../schemas/<module>.yaml
   ```
4. 如需自定义业务逻辑，在生成的 `backend/pymold/modules/<module>/service.py` 中覆写以下三个钩子，**不要破坏父类通用接口契约**：
   - `async def decorate(self, objs)`：用 `OtherService(self.session).get_identity_map_by_ids(ids)` 批量补齐关联展示字段。
   - `async def delete_sync(self, objs)`：删除主记录前在同一事务内级联删除子表或执行删除前校验（抛 `BusinessException`）。
   - `async def save_data(self, obj)`：保存前做业务规则校验或保存后初始化关联数据。
5. **无需手改入口文件**：
   - 后端 `pymold/app.py` 自动扫描注册 `pymold/modules/*/controller.py` 中的 `routers` / `router`。
   - 前端 `frontend/src/router/index.js` 通过 `import.meta.glob('./modules/*.js', { eager: true })` 自动加载路由并渲染侧边栏菜单。

## 3. 前后端 RPC 协议约定（不可破坏）

- **URL 格式**：前端 `invoke(service, method, params)` 发送 `POST /api/{service}/{method}`，Vite 开发代理重写 `/api` 后转发至后端 `POST /{service}/{method}`。
- **响应格式**：`{ "code": "OK", "message": "...", "data": ... }`。业务错误抛出 `BusinessException(message, code="B0001")` 返回 HTTP 200 + 非 `"OK"` 的 `code`，由前端 `invoke()` 自动弹出 `ElMessage.error`。
- **分页响应 (`ResultPage`)**：`{ pageNum, pageSize, totalRecord, totalPage, records }`。
- **唯一性校验 (`/exist`)**：前端 `useValidateUnique` 发送 `{ obj: { id: currentEditId || null, [field]: value } }`，后端返回布尔值（编辑态自动排除自身 `id`）。
- **审计上下文 (`CommData`)**：前端在请求头注入 URL 编码后的 `X-Comm-Data`（后端同时兼容 JSON body 中的 `commData`），自动填充 `create_user` / `update_user`。

## 4. 安全与校验清单

- `QueryBody` 字段名必须经 `resolve_column()` 校验是否在 SQLAlchemy ORM 列白名单内，禁止拼接原始 SQL。
- 修改后端或 CLI 后，必须运行 `cd backend && .venv/bin/pytest -v` 保证全量通过且无警告。
- 修改前端模板、组件或生成页面后，必须运行 `cd frontend && npm run build` 保证零报错通过。
- 严禁在 `frontend/package.json` 引入无法从公网 npm 安装的私有依赖。

## 5. 旧项目重构参考文档

- 重构已有项目（表结构映射与迁移、后端服务与 RPC 协议重构、前端三大模板选型矩阵及端到端验收清单）时，遵循 [docs/AI_REFACTOR_GUIDE.md](docs/AI_REFACTOR_GUIDE.md)。
