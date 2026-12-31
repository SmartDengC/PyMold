<script setup>
import { onMounted, ref } from "vue";
import { useRouter } from "vue-router";
import { get } from "@/utils/request";
import { dynamicRoutes } from "@/router";

const router = useRouter();
const healthStatus = ref("checking");
const mountedModules = ref([]);

const templateCards = [
  {
    layout: "single",
    badge: "SINGLE-PAGE",
    title: "单表标准页 · 物料标准字典",
    path: "/material-dict",
    desc: "包含关键字多字段模糊搜索、下拉筛选、分页、新增编辑弹窗与编码唯一性异步校验（/exist）。",
    highlights: ["BasePO 标准审计列", "QueryBody 动态条件编译", "useValidateUnique 唯一校验"],
  },
  {
    layout: "lr",
    badge: "LR-TREE",
    title: "左树右表 · 设备分类与台账",
    path: "/device-ledger",
    desc: "左侧基于 BaseTreeService 实现分类树增删改查、3 位路径编码、上移下移与级联删；右侧按分类过滤并由 decorate 批量填充分类名。",
    highlights: ["BaseTreeService 树服务", "moveUp / moveDown / deleteTree", "decorate 批量防 N+1 装饰"],
  },
  {
    layout: "tb",
    badge: "TB-MASTER",
    title: "上下主子表 · 工艺路线与工序",
    path: "/process-route",
    desc: "点击上方工艺路线行联动刷新下方工序子表；删除主表路线时在同一事务内通过 delete_sync 级联软删所有工序。",
    highlights: ["主子行高亮联动", "delete_sync 事务级联软删", "主子独立查询与弹窗"],
  },
];

onMounted(async () => {
  try {
    const res = await get("/health");
    if (res?.code === "OK") {
      healthStatus.value = "online";
      mountedModules.value = res.data?.modules || [];
    } else {
      healthStatus.value = "offline";
    }
  } catch {
    healthStatus.value = "offline";
  }
});
</script>

<template>
  <div class="overview-page">
    <section class="mold-card overview-hero">
      <div class="flex items-start justify-between gap-4 flex-wrap">
        <div>
          <div class="overview-kicker">PyMold MVP · FastAPI + PostgreSQL + Vue 3</div>
          <h1 class="overview-title">标准表驱动的全栈低代码模板基座</h1>
          <p class="overview-desc">
            用一份标准 YAML + 字段池定义，一键产出 PostgreSQL DDL、通用父类服务与控制器、以及开箱可交互的三类标准页面模板。
          </p>
        </div>
        <div class="overview-status" :class="`is-${healthStatus}`">
          <span class="status-dot" />
          <span v-if="healthStatus === 'online'">
            后端已连接 · {{ mountedModules.length }} 个服务前缀已挂载
          </span>
          <span v-else-if="healthStatus === 'checking'">正在检测后端服务...</span>
          <span v-else>后端未连接（请启动 uvicorn pymold.app:app）</span>
        </div>
      </div>

      <div class="overview-cli-bar">
        <code>pymold ddl schemas/material_dict.yaml --dialect postgresql</code>
        <code>pymold inspect --table t_material_dict -o schemas/out.yaml</code>
        <code>pymold gen schemas/material_dict.yaml</code>
      </div>
    </section>

    <section class="overview-grid">
      <article
        v-for="card in templateCards"
        :key="card.path"
        class="mold-card overview-card"
        @click="router.push(card.path)"
      >
        <div class="flex items-center justify-between mb-3">
          <span class="overview-card-badge">{{ card.badge }}</span>
          <el-icon class="text-[var(--mold-text-muted)]"><ArrowRight /></el-icon>
        </div>
        <h3 class="overview-card-title">{{ card.title }}</h3>
        <p class="overview-card-desc">{{ card.desc }}</p>
        <div class="overview-tags">
          <span v-for="tag in card.highlights" :key="tag" class="overview-tag">{{ tag }}</span>
        </div>
      </article>
    </section>

    <section class="mold-card p-5">
      <div class="flex items-center justify-between mb-3">
        <h3 class="m-0 text-14px font-600 text-[var(--mold-text)]">已自动挂载的前端模块路由</h3>
        <span class="text-12px text-[var(--mold-text-muted)]">
          通过 import.meta.glob('./modules/*.js') 零手改自动注册
        </span>
      </div>
      <div class="flex flex-wrap gap-2">
        <el-button
          v-for="r in dynamicRoutes"
          :key="r.path"
          size="small"
          plain
          @click="router.push(r.path)"
        >
          {{ r.meta?.title }} ({{ r.path }})
        </el-button>
      </div>
    </section>
  </div>
</template>

<style scoped>
.overview-page {
  flex: 0 0 auto;
  display: flex;
  flex-direction: column;
  gap: 16px;
}

.overview-hero {
  padding: 24px 26px;
  background: linear-gradient(135deg, #ffffff 0%, #f8fbff 100%);
}

.overview-kicker {
  font-family: var(--mold-font-mono);
  font-size: 12px;
  font-weight: 600;
  color: var(--mold-primary);
  margin-bottom: 6px;
}

.overview-title {
  margin: 0 0 8px;
  font-size: 22px;
  font-weight: 700;
  letter-spacing: -0.02em;
  color: var(--mold-text);
}

.overview-desc {
  margin: 0;
  max-width: 720px;
  color: var(--mold-text-secondary);
  line-height: 1.6;
}

.overview-status {
  display: inline-flex;
  align-items: center;
  gap: 8px;
  padding: 6px 12px;
  border-radius: 999px;
  font-size: 12.5px;
  font-weight: 500;
}

.overview-status .status-dot {
  width: 8px;
  height: 8px;
  border-radius: 999px;
  background: currentColor;
}

.overview-status.is-online {
  background: var(--mold-success-soft);
  color: var(--mold-success);
}
.overview-status.is-checking {
  background: var(--mold-surface-hover);
  color: var(--mold-text-secondary);
}
.overview-status.is-offline {
  background: var(--mold-danger-soft);
  color: var(--mold-danger);
}

.overview-cli-bar {
  margin-top: 18px;
  display: flex;
  flex-wrap: wrap;
  gap: 8px;
}

.overview-cli-bar code {
  font-family: var(--mold-font-mono);
  font-size: 12px;
  padding: 6px 10px;
  border-radius: 7px;
  background: #0f172a;
  color: #e2e8f0;
}

.overview-grid {
  display: grid;
  grid-template-columns: repeat(auto-fit, minmax(300px, 1fr));
  gap: 14px;
}

.overview-card {
  padding: 20px;
  cursor: pointer;
  transition: transform 0.16s ease, border-color 0.16s ease, box-shadow 0.16s ease;
}

.overview-card:hover {
  transform: translateY(-2px);
  border-color: var(--mold-primary-border);
  box-shadow: var(--mold-shadow-sm);
}

.overview-card-badge {
  font-family: var(--mold-font-mono);
  font-size: 11px;
  font-weight: 600;
  color: var(--mold-primary);
  background: var(--mold-primary-soft);
  padding: 2px 8px;
  border-radius: 999px;
}

.overview-card-title {
  margin: 0 0 8px;
  font-size: 15.5px;
  font-weight: 600;
  color: var(--mold-text);
}

.overview-card-desc {
  margin: 0 0 14px;
  font-size: 13px;
  line-height: 1.6;
  color: var(--mold-text-secondary);
}

.overview-tags {
  display: flex;
  flex-wrap: wrap;
  gap: 6px;
}

.overview-tag {
  font-size: 11.5px;
  padding: 2px 8px;
  border-radius: 6px;
  background: var(--mold-surface-subtle);
  border: 1px solid var(--mold-border);
  color: var(--mold-text-secondary);
}
</style>
