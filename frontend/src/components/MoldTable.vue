<script setup>
import { nextTick, onBeforeUnmount, onMounted, ref, watch } from "vue";
import { getOptionMeta } from "../utils/query";

const props = defineProps({
  columns: { type: Array, required: true },
  data: { type: Array, default: () => [] },
  page: {
    type: Object,
    default: () => ({ pageNum: 1, pageSize: 20, total: 0 }),
  },
  loading: { type: Boolean, default: false },
  selectable: { type: Boolean, default: true },
  highlightCurrentRow: { type: Boolean, default: false },
  showPagination: { type: Boolean, default: true },
  showActions: { type: Boolean, default: true },
  actionWidth: { type: Number, default: 128 },
  fillHeight: { type: Boolean, default: true },
  maxHeight: { type: [Number, String], default: undefined },
});

const emit = defineEmits([
  "selection-change",
  "current-change",
  "page-change",
  "page-size-change",
  "view",
  "edit",
  "delete",
]);

const tableRef = ref(null);
const hasScrollY = ref(false);
let scrollObserver = null;
let scrollRaf = null;

const syncScrollY = () => {
  const wrap = tableRef.value?.$el?.querySelector(".el-scrollbar__wrap");
  if (!wrap) {
    hasScrollY.value = false;
    return;
  }
  const offsetHeight = wrap.offsetHeight - 4;
  if (offsetHeight <= 0 || wrap.scrollHeight <= 0) {
    hasScrollY.value = false;
    return;
  }
  // Match Element Plus ElScrollbar's vertical thumb visibility threshold (minSize = 20)
  // because ElTable does not reliably toggle .el-table--scrollable-y on async data updates.
  const originalHeight = (offsetHeight * offsetHeight) / wrap.scrollHeight;
  hasScrollY.value = Math.max(originalHeight, 20) + 4 < offsetHeight;
};

const scheduleSyncScrollY = () => {
  if (scrollRaf !== null) return;
  scrollRaf = requestAnimationFrame(() => {
    scrollRaf = null;
    syncScrollY();
  });
};

onMounted(() => {
  nextTick(() => {
    syncScrollY();
    if (typeof ResizeObserver === "undefined") return;
    const el = tableRef.value?.$el;
    if (!el) return;
    scrollObserver = new ResizeObserver(scheduleSyncScrollY);
    const wrap = el.querySelector(".el-scrollbar__wrap");
    const view = el.querySelector(".el-scrollbar__view");
    if (wrap) scrollObserver.observe(wrap);
    if (view) scrollObserver.observe(view);
  });
});

watch(
  () => [props.data, props.fillHeight, props.maxHeight],
  () => nextTick(scheduleSyncScrollY),
);

onBeforeUnmount(() => {
  if (scrollRaf !== null) {
    cancelAnimationFrame(scrollRaf);
    scrollRaf = null;
  }
  scrollObserver?.disconnect();
  scrollObserver = null;
});

const setCurrentRow = (row) => {
  tableRef.value?.setCurrentRow(row);
};

defineExpose({ setCurrentRow });
</script>

<template>
  <div class="mold-table-wrap" :class="{ 'is-fill': fillHeight }">
    <div class="mold-table-body" :class="{ 'has-scroll-y': hasScrollY }">
      <el-table
        ref="tableRef"
        v-loading="loading"
        :data="data"
        row-key="id"
        :highlight-current-row="highlightCurrentRow"
        :height="fillHeight ? '100%' : undefined"
        :max-height="fillHeight ? undefined : maxHeight"
        class="mold-table mold-u-w-full"
        @selection-change="(rows) => emit('selection-change', rows)"
        @current-change="(row) => emit('current-change', row)"
      >
        <el-table-column v-if="selectable" type="selection" width="46" align="center" />

        <el-table-column
          v-for="col in columns"
          :key="col.key"
          :prop="col.key"
          :label="col.title"
          :width="col.width"
          :min-width="col.minWidth || 110"
          :align="col.align || 'left'"
          show-overflow-tooltip
        >
          <template #default="{ row }">
            <slot :name="`cell-${col.key}`" :row="row" :value="row[col.key]">
              <template v-if="col.options && getOptionMeta(col.options, row[col.key])">
                <span
                  class="mold-pill"
                  :class="`is-${getOptionMeta(col.options, row[col.key]).tone}`"
                >
                  <span class="mold-pill-dot" />
                  {{ getOptionMeta(col.options, row[col.key]).label }}
                </span>
              </template>
              <span
                v-else
                :class="{
                  'mold-code-cell mold-tabular': col.key === 'code' || col.key.endsWith('Code'),
                  'mold-tabular':
                    col.key.includes('Time') ||
                    col.key.includes('Price') ||
                    col.key.includes('No') ||
                    col.key.includes('Minutes'),
                }"
              >
                {{ row[col.key] ?? "—" }}
              </span>
            </slot>
          </template>
        </el-table-column>

        <el-table-column
          v-if="showActions"
          label="操作"
          :width="actionWidth"
          fixed="right"
          align="center"
          header-align="center"
        >
          <template #default="{ row }">
            <slot name="action" :row="row">
              <div class="mold-row-actions">
                <el-tooltip content="查看" placement="top" :show-after="300">
                  <button
                    type="button"
                    class="mold-action-icon is-view"
                    aria-label="查看"
                    @click.stop="emit('view', row)"
                  >
                    <el-icon :size="15"><View /></el-icon>
                  </button>
                </el-tooltip>
                <el-tooltip content="编辑" placement="top" :show-after="300">
                  <button
                    type="button"
                    class="mold-action-icon is-edit"
                    aria-label="编辑"
                    @click.stop="emit('edit', row)"
                  >
                    <el-icon :size="15"><EditPen /></el-icon>
                  </button>
                </el-tooltip>
                <el-tooltip content="删除" placement="top" :show-after="300">
                  <button
                    type="button"
                    class="mold-action-icon is-delete"
                    aria-label="删除"
                    @click.stop="emit('delete', row)"
                  >
                    <el-icon :size="15"><Delete /></el-icon>
                  </button>
                </el-tooltip>
              </div>
            </slot>
          </template>
        </el-table-column>

        <template #empty>
          <div class="mold-empty">
            <el-icon :size="30" class="mold-empty-icon"><Document /></el-icon>
            <div class="mold-empty-text">暂无数据记录</div>
          </div>
        </template>
      </el-table>
    </div>

    <div v-if="showPagination" class="mold-pagination">
      <span class="mold-pagination-total mold-tabular">
        共 <strong class="mold-pagination-num">{{ page.total }}</strong> 条记录
      </span>
      <el-pagination
        background
        size="small"
        layout="sizes, prev, pager, next"
        :total="page.total"
        :current-page="page.pageNum"
        :page-size="page.pageSize"
        :page-sizes="[10, 20, 50, 100]"
        @current-change="(p) => emit('page-change', p)"
        @size-change="(s) => emit('page-size-change', s)"
      />
    </div>
  </div>
</template>

<style scoped>
.mold-table-wrap {
  display: flex;
  flex-direction: column;
  min-height: 0;
}

.mold-table-wrap.is-fill {
  flex: 1;
}

.mold-table-body {
  --mold-table-vscrollbar-gutter: 12px;
  flex: 1;
  min-height: 0;
  display: flex;
  flex-direction: column;
  overflow: hidden;
}

/* Reserve a dedicated right-side lane for Element Plus's overlay vertical scrollbar
   so it never overlaps the fixed-right action column (or narrow custom action slots).
   Shrinking the outer container keeps TableLayout's clientWidth, header/body alignment,
   and scrollX detection exact with zero spurious horizontal overflow. */
.mold-table-body.has-scroll-y {
  padding-right: var(--mold-table-vscrollbar-gutter);
}

.mold-table-body :deep(.mold-table.el-table > .el-table__inner-wrapper > .el-table__header-wrapper) {
  border-top-left-radius: var(--mold-radius-md);
  border-top-right-radius: var(--mold-radius-md);
}

.mold-table-body.has-scroll-y :deep(.mold-table.el-table),
.mold-table-body.has-scroll-y :deep(.mold-table.el-table > .el-table__inner-wrapper > .el-table__body-wrapper),
.mold-table-body.has-scroll-y :deep(.mold-table.el-table > .el-table__inner-wrapper > .el-table__body-wrapper > .el-scrollbar) {
  overflow: visible;
  min-height: 0;
}

.mold-table-body.has-scroll-y :deep(.mold-table.el-table > .el-table__inner-wrapper > .el-table__body-wrapper > .el-scrollbar > .el-scrollbar__bar.is-vertical) {
  right: calc(-1 * var(--mold-table-vscrollbar-gutter));
  width: var(--mold-table-vscrollbar-gutter);
  padding: 0 3px;
  box-sizing: border-box;
}

.mold-code-cell {
  font-family: var(--mold-font-mono);
  font-size: 12.5px;
  color: var(--mold-text);
  background: var(--mold-surface-subtle);
  border: 1px solid var(--mold-border);
  border-radius: 5px;
  padding: 1px 6px;
}

.mold-pill {
  display: inline-flex;
  align-items: center;
  gap: 6px;
  padding: 2px 9px;
  border-radius: 999px;
  font-size: 12px;
  font-weight: 500;
  line-height: 1.5;
}

.mold-pill-dot {
  width: 6px;
  height: 6px;
  border-radius: 999px;
  background: currentColor;
}

.mold-pill.is-success {
  color: var(--mold-success);
  background: var(--mold-success-soft);
}
.mold-pill.is-warning {
  color: var(--mold-warning);
  background: var(--mold-warning-soft);
}
.mold-pill.is-danger {
  color: var(--mold-danger);
  background: var(--mold-danger-soft);
}
.mold-pill.is-primary {
  color: var(--mold-primary);
  background: var(--mold-primary-soft);
}
.mold-pill.is-neutral {
  color: var(--mold-text-secondary);
  background: var(--mold-surface-hover);
}

.mold-pagination {
  flex-shrink: 0;
  margin-top: auto;
  display: flex;
  align-items: center;
  justify-content: space-between;
  padding: 12px 4px 2px;
  border-top: 1px solid var(--mold-border);
}

.mold-empty {
  display: flex;
  flex-direction: column;
  align-items: center;
  justify-content: center;
  padding: 28px 0;
}

.mold-empty-icon {
  color: var(--mold-text-muted);
  margin-bottom: 8px;
}

.mold-empty-text {
  font-size: 13px;
  color: var(--mold-text-muted);
}

.mold-pagination-total {
  font-size: 12.5px;
  color: var(--mold-text-muted);
}

.mold-pagination-num {
  color: var(--mold-text);
  font-weight: 600;
}
</style>
