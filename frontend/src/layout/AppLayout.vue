<script setup>
import { computed, ref } from "vue";
import { useRoute, useRouter } from "vue-router";
import { dynamicRoutes } from "@/router";
import { OPERATOR_PRESETS, useUserStore } from "@/store/useUserStore";

const route = useRoute();
const router = useRouter();
const userStore = useUserStore();
const collapsed = ref(false);

const navItems = computed(() => [
  {
    path: "/overview",
    title: "工作台概览",
    icon: "Odometer",
    layout: "overview",
  },
  ...dynamicRoutes.map((r) => ({
    path: r.path,
    title: r.meta?.title || r.name,
    icon: r.meta?.icon || "Grid",
    layout: r.meta?.layout || "single",
  })),
]);

const layoutBadgeMap = {
  overview: { text: "WORKSPACE", tone: "neutral" },
  single: { text: "SINGLE-PAGE", tone: "primary" },
  lr: { text: "LR-TREE", tone: "success" },
  tb: { text: "TB-MASTER", tone: "warning" },
};

const currentBadge = computed(() => layoutBadgeMap[route.meta?.layout] || layoutBadgeMap.overview);

const handleOperatorChange = (code) => {
  const found = OPERATOR_PRESETS.find((item) => item.userCode === code);
  if (found) userStore.setOperator(found);
};
</script>

<template>
  <div class="mold-shell" :class="{ 'is-collapsed': collapsed }">
    <!-- Dark Slate Sidebar -->
    <aside class="mold-sidebar">
      <div class="mold-brand" @click="router.push('/overview')">
        <div class="mold-brand-logo">
          <span>PM</span>
        </div>
        <div v-if="!collapsed" class="mold-brand-text">
          <div class="mold-brand-name">PyMold</div>
          <div class="mold-brand-sub">Table-Driven Studio</div>
        </div>
      </div>

      <nav class="mold-nav">
        <div v-if="!collapsed" class="mold-nav-group">工作台与模板模块</div>
        <button
          v-for="item in navItems"
          :key="item.path"
          type="button"
          class="mold-nav-item"
          :class="{ 'is-active': route.path === item.path }"
          @click="router.push(item.path)"
        >
          <el-icon :size="17" class="shrink-0">
            <component :is="item.icon" />
          </el-icon>
          <span v-if="!collapsed" class="truncate flex-1 text-left">{{ item.title }}</span>
          <span
            v-if="!collapsed && item.layout !== 'overview'"
            class="mold-nav-tag"
          >
            {{ item.layout.toUpperCase() }}
          </span>
        </button>
      </nav>

      <div class="mold-sidebar-footer">
        <button type="button" class="mold-collapse-btn" @click="collapsed = !collapsed">
          <el-icon :size="16">
            <Expand v-if="collapsed" />
            <Fold v-else />
          </el-icon>
          <span v-if="!collapsed">收起侧栏</span>
        </button>
      </div>
    </aside>

    <!-- Main Area -->
    <div class="mold-main-wrap">
      <header class="mold-topbar">
        <div class="flex items-center gap-3 min-w-0">
          <span class="mold-topbar-title">{{ route.meta?.title || "PyMold" }}</span>
          <span class="mold-layout-badge" :class="`is-${currentBadge.tone}`">
            {{ currentBadge.text }}
          </span>
        </div>

        <div class="flex items-center gap-3">
          <el-tooltip content="切换 CommData 审计操作人，保存记录时自动写入 createUser / updateUser" placement="bottom">
            <div class="mold-operator-picker">
              <span class="mold-operator-dot" />
              <el-select
                :model-value="userStore.operator.userCode"
                size="small"
                style="width: 148px"
                @update:model-value="handleOperatorChange"
              >
                <el-option
                  v-for="op in OPERATOR_PRESETS"
                  :key="op.userCode"
                  :label="`${op.userName} (${op.userCode})`"
                  :value="op.userCode"
                />
              </el-select>
            </div>
          </el-tooltip>
        </div>
      </header>

      <main class="mold-content">
        <router-view />
      </main>
    </div>
  </div>
</template>

<style scoped>
.mold-shell {
  display: flex;
  width: 100%;
  height: 100vh;
  overflow: hidden;
  background: var(--mold-bg);
}

.mold-sidebar {
  width: var(--mold-sidebar-width);
  flex-shrink: 0;
  background: var(--mold-sidebar-bg);
  color: var(--mold-sidebar-text);
  display: flex;
  flex-direction: column;
  transition: width 0.2s ease;
  border-right: 1px solid rgba(148, 163, 184, 0.12);
}

.mold-shell.is-collapsed .mold-sidebar {
  width: var(--mold-sidebar-collapsed);
}

.mold-brand {
  height: var(--mold-topbar-height);
  display: flex;
  align-items: center;
  gap: 11px;
  padding: 0 16px;
  cursor: pointer;
  border-bottom: 1px solid rgba(148, 163, 184, 0.12);
}

.mold-brand-logo {
  width: 34px;
  height: 34px;
  border-radius: 9px;
  background: linear-gradient(135deg, #3b82f6 0%, #1d4ed8 100%);
  color: #ffffff;
  display: flex;
  align-items: center;
  justify-content: center;
  font-weight: 700;
  font-size: 13px;
  letter-spacing: 0.03em;
  flex-shrink: 0;
  box-shadow: 0 4px 12px rgba(37, 99, 235, 0.35);
}

.mold-brand-name {
  font-size: 15px;
  font-weight: 700;
  color: #f8fafc;
  line-height: 1.2;
}

.mold-brand-sub {
  font-size: 11px;
  color: #94a3b8;
  margin-top: 1px;
}

.mold-nav {
  flex: 1;
  padding: 14px 10px;
  display: flex;
  flex-direction: column;
  gap: 4px;
  overflow-y: auto;
}

.mold-nav-group {
  padding: 4px 10px 8px;
  font-size: 11px;
  font-weight: 600;
  letter-spacing: 0.04em;
  text-transform: uppercase;
  color: #64748b;
}

.mold-nav-item {
  width: 100%;
  display: flex;
  align-items: center;
  gap: 10px;
  padding: 9px 12px;
  border: none;
  border-radius: 8px;
  background: transparent;
  color: var(--mold-sidebar-text);
  font-size: 13.5px;
  font-weight: 500;
  cursor: pointer;
  transition: background-color 0.15s ease, color 0.15s ease;
}

.mold-nav-item:hover {
  background: rgba(255, 255, 255, 0.06);
  color: #f8fafc;
}

.mold-nav-item.is-active {
  background: var(--mold-primary);
  color: var(--mold-sidebar-text-active);
  box-shadow: 0 4px 12px rgba(37, 99, 235, 0.28);
}

.mold-nav-tag {
  font-size: 10px;
  font-weight: 600;
  padding: 1px 6px;
  border-radius: 4px;
  background: rgba(255, 255, 255, 0.12);
  color: rgba(255, 255, 255, 0.85);
}

.mold-sidebar-footer {
  padding: 10px;
  border-top: 1px solid rgba(148, 163, 184, 0.12);
}

.mold-collapse-btn {
  width: 100%;
  display: flex;
  align-items: center;
  justify-content: center;
  gap: 8px;
  padding: 8px;
  border: none;
  border-radius: 8px;
  background: rgba(255, 255, 255, 0.04);
  color: #94a3b8;
  font-size: 12.5px;
  cursor: pointer;
}

.mold-collapse-btn:hover {
  background: rgba(255, 255, 255, 0.09);
  color: #f8fafc;
}

.mold-main-wrap {
  flex: 1;
  min-width: 0;
  display: flex;
  flex-direction: column;
  overflow: hidden;
}

.mold-topbar {
  height: var(--mold-topbar-height);
  flex-shrink: 0;
  background: var(--mold-surface);
  border-bottom: 1px solid var(--mold-border);
  padding: 0 22px;
  display: flex;
  align-items: center;
  justify-content: space-between;
  gap: 16px;
}

.mold-topbar-title {
  font-size: 15px;
  font-weight: 600;
  color: var(--mold-text);
}

.mold-layout-badge {
  font-family: var(--mold-font-mono);
  font-size: 11px;
  font-weight: 600;
  padding: 2px 8px;
  border-radius: 999px;
}

.mold-layout-badge.is-primary {
  background: var(--mold-primary-soft);
  color: var(--mold-primary);
}
.mold-layout-badge.is-success {
  background: var(--mold-success-soft);
  color: var(--mold-success);
}
.mold-layout-badge.is-warning {
  background: var(--mold-warning-soft);
  color: var(--mold-warning);
}
.mold-layout-badge.is-neutral {
  background: var(--mold-surface-hover);
  color: var(--mold-text-secondary);
}

.mold-operator-picker {
  display: flex;
  align-items: center;
  gap: 8px;
}

.mold-operator-dot {
  width: 8px;
  height: 8px;
  border-radius: 999px;
  background: var(--mold-success);
}

.mold-content {
  flex: 1;
  min-height: 0;
  display: flex;
  flex-direction: column;
  overflow-y: auto;
  padding: 16px 20px;
}
</style>
