<script setup>
import { ref, watch } from "vue";

const props = defineProps({
  title: { type: String, default: "分类目录" },
  type: { type: String, default: "tree" }, // tree | list
  data: { type: Array, default: () => [] },
  labelField: { type: String, default: "name" },
  activeId: { type: [Number, String, null], default: null },
  loading: { type: Boolean, default: false },
});

const emit = defineEmits([
  "select",
  "add-root",
  "add-child",
  "edit",
  "move-up",
  "move-down",
  "delete",
]);

const keyword = ref("");
const treeRef = ref(null);

watch(keyword, (val) => {
  treeRef.value?.filter(val);
});

const filterNode = (value, data) => {
  if (!value) return true;
  const text = String(data[props.labelField] ?? data.name ?? "").toLowerCase();
  const code = String(data.code ?? "").toLowerCase();
  return text.includes(value.toLowerCase()) || code.includes(value.toLowerCase());
};
</script>

<template>
  <aside class="mold-aside mold-card">
    <div class="mold-aside-header">
      <div class="mold-u-row mold-u-min-w-0">
        <span class="mold-aside-title">{{ title }}</span>
      </div>
      <el-tooltip content="新建根节点" placement="top">
        <el-button type="primary" size="small" plain circle @click="emit('add-root')">
          <el-icon><Plus /></el-icon>
        </el-button>
      </el-tooltip>
    </div>

    <div class="mold-aside-search">
      <el-input v-model="keyword" placeholder="筛选分类名称 / 编码..." clearable size="small">
        <template #prefix>
          <el-icon><Search /></el-icon>
        </template>
      </el-input>
    </div>

    <div class="mold-aside-body" v-loading="loading">
      <button
        type="button"
        class="mold-aside-all"
        :class="{ 'is-active': activeId === null }"
        @click="emit('select', null)"
      >
        <el-icon :size="14"><Grid /></el-icon>
        <span>全部数据</span>
      </button>

      <el-tree
        v-if="type === 'tree'"
        ref="treeRef"
        :data="data"
        node-key="id"
        default-expand-all
        :expand-on-click-node="false"
        :filter-node-method="filterNode"
        class="mold-tree"
        @node-click="(node) => emit('select', node)"
      >
        <template #default="{ data: node }">
          <div class="mold-tree-row" :class="{ 'is-active': activeId === node.id }">
            <div class="mold-tree-label">
              <el-icon :size="14" class="mold-u-shrink-0 mold-tree-icon">
                <FolderOpened v-if="node.children?.length" />
                <Document v-else />
              </el-icon>
              <span class="mold-u-truncate">{{ node[labelField] || node.name }}</span>
            </div>
            <div class="mold-tree-ops" @click.stop>
              <el-tooltip content="新增子分类" placement="top" :show-after="300">
                <button type="button" class="mold-icon-btn" aria-label="新增子分类" @click="emit('add-child', node)">
                  <el-icon :size="13"><Plus /></el-icon>
                </button>
              </el-tooltip>
              <el-tooltip content="上移" placement="top" :show-after="300">
                <button type="button" class="mold-icon-btn" aria-label="上移" @click="emit('move-up', node)">
                  <el-icon :size="13"><Top /></el-icon>
                </button>
              </el-tooltip>
              <el-tooltip content="下移" placement="top" :show-after="300">
                <button type="button" class="mold-icon-btn" aria-label="下移" @click="emit('move-down', node)">
                  <el-icon :size="13"><Bottom /></el-icon>
                </button>
              </el-tooltip>
              <el-tooltip content="编辑" placement="top" :show-after="300">
                <button type="button" class="mold-icon-btn" aria-label="编辑" @click="emit('edit', node)">
                  <el-icon :size="13"><EditPen /></el-icon>
                </button>
              </el-tooltip>
              <el-tooltip content="删除子树" placement="top" :show-after="300">
                <button type="button" class="mold-icon-btn is-danger" aria-label="删除子树" @click="emit('delete', node)">
                  <el-icon :size="13"><Delete /></el-icon>
                </button>
              </el-tooltip>
            </div>
          </div>
        </template>
      </el-tree>

      <div v-else class="mold-list-group">
        <div
          v-for="item in data"
          :key="item.id"
          class="mold-tree-row"
          :class="{ 'is-active': activeId === item.id }"
          @click="emit('select', item)"
        >
          <span class="mold-u-truncate">{{ item[labelField] || item.name }}</span>
          <div class="mold-tree-ops" @click.stop>
            <el-tooltip content="编辑" placement="top" :show-after="300">
              <button type="button" class="mold-icon-btn" aria-label="编辑" @click="emit('edit', item)">
                <el-icon :size="13"><EditPen /></el-icon>
              </button>
            </el-tooltip>
            <el-tooltip content="删除" placement="top" :show-after="300">
              <button type="button" class="mold-icon-btn is-danger" aria-label="删除" @click="emit('delete', item)">
                <el-icon :size="13"><Delete /></el-icon>
              </button>
            </el-tooltip>
          </div>
        </div>
      </div>
    </div>
  </aside>
</template>

<style scoped>
.mold-aside {
  width: 286px;
  align-self: stretch;
  min-height: 0;
  flex-shrink: 0;
  display: flex;
  flex-direction: column;
  overflow: hidden;
}

.mold-aside-header {
  display: flex;
  align-items: center;
  justify-content: space-between;
  padding: 14px 16px 10px;
  border-bottom: 1px solid var(--mold-border);
}

.mold-aside-title {
  font-size: 14px;
  font-weight: 600;
  color: var(--mold-text);
}

.mold-aside-search {
  padding: 10px 12px 6px;
}

.mold-aside-body {
  flex: 1;
  overflow-y: auto;
  padding: 6px 10px 14px;
}

.mold-aside-all {
  width: 100%;
  display: flex;
  align-items: center;
  gap: 8px;
  padding: 7px 10px;
  margin-bottom: 6px;
  border: none;
  border-radius: var(--mold-radius-sm);
  background: transparent;
  color: var(--mold-text-secondary);
  font-size: 13px;
  font-weight: 500;
  cursor: pointer;
  transition: all 0.15s ease;
}

.mold-aside-all:hover {
  background: var(--mold-surface-hover);
  color: var(--mold-text);
}

.mold-aside-all.is-active {
  background: var(--mold-primary-soft);
  color: var(--mold-primary);
  font-weight: 600;
}

.mold-tree :deep(.el-tree-node__content) {
  height: auto;
  padding-top: 2px;
  padding-bottom: 2px;
  border-radius: var(--mold-radius-sm);
  background: transparent !important;
}

.mold-tree-row {
  flex: 1;
  min-width: 0;
  display: flex;
  align-items: center;
  justify-content: space-between;
  gap: 6px;
  padding: 5px 8px;
  border-radius: var(--mold-radius-sm);
  color: var(--mold-text-secondary);
  font-size: 13px;
  cursor: pointer;
  transition: background-color 0.14s ease, color 0.14s ease;
}

.mold-tree-row:hover {
  background: var(--mold-surface-hover);
  color: var(--mold-text);
}

.mold-tree-row.is-active {
  background: var(--mold-primary-soft);
  color: var(--mold-primary);
  font-weight: 600;
}

.mold-tree-label {
  display: flex;
  align-items: center;
  gap: 6px;
  min-width: 0;
  flex: 1;
}

.mold-tree-ops {
  display: flex;
  align-items: center;
  gap: 2px;
  opacity: 0;
  transition: opacity 0.14s ease;
}

.mold-tree-row:hover .mold-tree-ops,
.mold-tree-row.is-active .mold-tree-ops {
  opacity: 1;
}

.mold-icon-btn {
  display: inline-flex;
  align-items: center;
  justify-content: center;
  width: 22px;
  height: 22px;
  border: none;
  border-radius: 4px;
  background: transparent;
  color: var(--mold-text-secondary);
  cursor: pointer;
}

.mold-icon-btn:hover {
  background: rgba(37, 99, 235, 0.12);
  color: var(--mold-primary);
}

.mold-icon-btn.is-danger:hover {
  background: var(--mold-danger-soft);
  color: var(--mold-danger);
}

.mold-tree-icon {
  opacity: 0.7;
}

.mold-list-group {
  display: flex;
  flex-direction: column;
  gap: 4px;
  margin-top: 4px;
}
</style>
