<script setup>
import { ref } from "vue";
import { getOptionMeta } from "@/utils/query";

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
  actionWidth: { type: Number, default: 148 },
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

const setCurrentRow = (row) => {
  tableRef.value?.setCurrentRow(row);
};

defineExpose({ setCurrentRow });
</script>

<template>
  <div class="mold-table-wrap">
    <el-table
      ref="tableRef"
      v-loading="loading"
      :data="data"
      row-key="id"
      :highlight-current-row="highlightCurrentRow"
      :max-height="maxHeight"
      class="mold-table w-full"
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
        align="right"
      >
        <template #default="{ row }">
          <slot name="action" :row="row">
            <div class="mold-row-actions">
              <button type="button" class="mold-action-btn is-view" @click.stop="emit('view', row)">
                查看
              </button>
              <button type="button" class="mold-action-btn is-edit" @click.stop="emit('edit', row)">
                编辑
              </button>
              <button
                type="button"
                class="mold-action-btn is-delete"
                @click.stop="emit('delete', row)"
              >
                删除
              </button>
            </div>
          </slot>
        </template>
      </el-table-column>

      <template #empty>
        <div class="mold-empty">
          <el-icon :size="30" class="text-[var(--mold-text-muted)] mb-2"><Document /></el-icon>
          <div class="text-13px text-[var(--mold-text-muted)]">暂无数据记录</div>
        </div>
      </template>
    </el-table>

    <div v-if="showPagination" class="mold-pagination">
      <span class="text-12.5px text-[var(--mold-text-muted)] mold-tabular">
        共 <strong class="text-[var(--mold-text)] font-600">{{ page.total }}</strong> 条记录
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
  display: flex;
  align-items: center;
  justify-content: space-between;
  padding: 12px 4px 2px;
}

.mold-empty {
  display: flex;
  flex-direction: column;
  align-items: center;
  justify-content: center;
  padding: 28px 0;
}
</style>
