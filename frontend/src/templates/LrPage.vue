<script setup>
import { ElMessage, ElMessageBox } from "element-plus";
import { nextTick, onMounted, ref } from "vue";
import { invoke } from "@/api/base";
import MoldDialog from "@/components/MoldDialog.vue";
import MoldForm from "@/components/MoldForm.vue";
import MoldTable from "@/components/MoldTable.vue";
import MoldTreeAside from "@/components/MoldTreeAside.vue";
import { useAside, useModalForm, useTable } from "@/hooks/useCustom";
import { buildQueryPayload } from "@/utils/query";

const props = defineProps({
  title: { type: String, required: true },
  leftTitle: { type: String, default: "分类目录" },
  rightTitle: { type: String, default: "数据列表" },
  asideType: { type: String, default: "tree" },
  asideLabelField: { type: String, default: "name" },
  asideService: { type: String, required: true },
  tableService: { type: String, required: true },
  foreignKey: { type: String, required: true },
  asideFormItems: { type: Array, required: true },
  asideDefaultForm: { type: Object, default: () => ({}) },
  asideFormRules: { type: Object, default: () => ({}) },
  searchItems: { type: Array, default: () => [] },
  keywordFields: { type: Array, default: () => [] },
  columns: { type: Array, required: true },
  formItems: { type: Array, required: true },
  defaultForm: { type: Object, default: () => ({}) },
  formRules: { type: Object, default: () => ({}) },
});

const emit = defineEmits(["open-aside-form", "open-table-form"]);

// ---- Left Aside Tree/List ----
const activeNode = ref(null);
const { asideData, asideQuery, loading: asideLoading } = useAside(
  props.asideType,
  props.asideService,
  null,
  {},
  "records",
  true,
);

const asideFormRef = ref(null);
const asideFormData = ref({ ...props.asideDefaultForm });
const {
  modal: asideModal,
  submit: asideSubmit,
  cancel: asideCancel,
  open: asideOpen,
} = useModalForm(props.asideService);

const openAsideModal = (node = null, parentNode = null) => {
  const isEdit = Boolean(node?.id);
  emit("open-aside-form", isEdit ? node : null);
  const customTitle = isEdit
    ? `编辑${props.leftTitle}`
    : parentNode
      ? `在「${parentNode[props.asideLabelField] || parentNode.name}」下新建子分类`
      : `新建根分类`;
  asideOpen(isEdit ? node : null, false, customTitle);
  asideFormData.value = isEdit
    ? { ...props.asideDefaultForm, ...node }
    : { ...props.asideDefaultForm, parentId: parentNode?.id ?? 0 };
  nextTick(() => asideFormRef.value?.clearValidate());
};

const submitAsideForm = async () => {
  const valid = await asideFormRef.value?.validate().catch(() => false);
  if (!valid) return;
  const saved = await asideSubmit(asideFormData.value);
  if (saved) {
    await asideQuery();
    await runSearch(false);
  }
};

const handleMoveNode = async (node, action) => {
  const moved = await invoke(props.asideService, action, { id: node.id });
  if (moved) {
    ElMessage.success(action === "moveUp" ? "已上移" : "已下移");
    await asideQuery();
  } else {
    ElMessage.info(action === "moveUp" ? "已在同级最前" : "已在同级最后");
  }
};

const handleDeleteAside = (node) => {
  const method = props.asideType === "tree" ? "deleteTree" : "delete";
  const tip =
    props.asideType === "tree"
      ? `确认删除分类「${node[props.asideLabelField] || node.name}」及其所有子节点？`
      : `确认删除「${node[props.asideLabelField] || node.name}」？`;
  ElMessageBox.confirm(tip, "删除确认", {
    type: "warning",
    confirmButtonText: "确认删除",
    cancelButtonText: "取消",
  })
    .then(async () => {
      await invoke(props.asideService, method, { id: node.id }, "删除成功");
      if (activeNode.value?.id === node.id) {
        activeNode.value = null;
      }
      await asideQuery();
      await runSearch(true);
    })
    .catch(() => {});
};

const collectSubtreeIds = (node) => {
  if (!node) return [];
  const ids = [node.id];
  if (Array.isArray(node.children)) {
    for (const child of node.children) {
      ids.push(...collectSubtreeIds(child));
    }
  }
  return ids;
};

// ---- Right Table ----
const searchForm = ref({});
const queryParams = ref({});
const {
  tableData,
  selectedData,
  page,
  loading: tableLoading,
  query,
  remove,
  onSelect,
  onPageChange,
  onPageSizeChange,
} = useTable(queryParams, props.tableService);

const runSearch = async (initPage = true) => {
  const extraConditions = [];
  if (activeNode.value) {
    const ids = collectSubtreeIds(activeNode.value);
    extraConditions.push(
      ids.length > 1
        ? { field: props.foreignKey, type: "in", value: ids }
        : { field: props.foreignKey, type: "eq", value: ids[0] },
    );
  }
  queryParams.value = buildQueryPayload(
    props.searchItems,
    searchForm.value,
    props.keywordFields,
    extraConditions,
  );
  await query(initPage);
};

const handleSelectAside = async (node) => {
  activeNode.value = node;
  await runSearch(true);
};

const resetSearch = async () => {
  searchForm.value = {};
  await runSearch(true);
};

// Right Table Modal
const tableFormRef = ref(null);
const tableFormData = ref({ ...props.defaultForm });
const {
  modal: tableModal,
  submit: tableSubmit,
  cancel: tableCancel,
  open: tableOpen,
} = useModalForm(props.tableService);

const openTableModal = (row = null, view = false) => {
  const isRow = row && typeof row === "object" && "id" in row;
  if (!isRow && !activeNode.value) {
    ElMessage.warning(`请先在左侧「${props.leftTitle}」选择一个分类节点`);
    return;
  }
  emit("open-table-form", isRow ? row : null);
  tableOpen(isRow ? row : null, view);
  tableFormData.value = isRow
    ? { ...props.defaultForm, ...row }
    : { ...props.defaultForm, [props.foreignKey]: activeNode.value.id };
  nextTick(() => tableFormRef.value?.clearValidate());
};

const submitTableForm = async () => {
  const valid = await tableFormRef.value?.validate().catch(() => false);
  if (!valid) return;
  const saved = await tableSubmit(tableFormData.value);
  if (saved) {
    await runSearch(false);
  }
};

const handleDeleteRow = (row) => {
  ElMessageBox.confirm(`确认删除「${row.name || row.code || row.id}」？`, "删除确认", {
    type: "warning",
    confirmButtonText: "确认删除",
    cancelButtonText: "取消",
  })
    .then(() => remove(row))
    .catch(() => {});
};

const handleBatchDelete = () => {
  ElMessageBox.confirm(`确认批量删除已勾选的 ${selectedData.value.length} 条记录？`, "批量删除确认", {
    type: "warning",
    confirmButtonText: "确认删除",
    cancelButtonText: "取消",
  })
    .then(() => remove("batch"))
    .catch(() => {});
};

onMounted(() => {
  runSearch(true);
});
</script>

<template>
  <div class="mold-lr-page">
    <MoldTreeAside
      :title="leftTitle"
      :type="asideType"
      :data="asideData"
      :label-field="asideLabelField"
      :active-id="activeNode?.id ?? null"
      :loading="asideLoading"
      @select="handleSelectAside"
      @add-root="openAsideModal(null, null)"
      @add-child="(node) => openAsideModal(null, node)"
      @edit="(node) => openAsideModal(node, null)"
      @move-up="(node) => handleMoveNode(node, 'moveUp')"
      @move-down="(node) => handleMoveNode(node, 'moveDown')"
      @delete="handleDeleteAside"
    />

    <div class="mold-lr-main">
      <section v-if="searchItems.length" class="mold-card mold-filter-card">
        <MoldForm v-model="searchForm" :items="searchItems" inline @submit="runSearch(true)">
          <template #actions>
            <div class="flex items-center gap-2 ml-auto">
              <el-button type="primary" @click="runSearch(true)">
                <el-icon class="mr-1"><Search /></el-icon>
                查询
              </el-button>
              <el-button @click="resetSearch">重置</el-button>
            </div>
          </template>
        </MoldForm>
      </section>

      <section class="mold-card mold-table-card">
        <div class="mold-card-toolbar">
          <div class="flex items-center gap-2.5 flex-wrap">
            <h2 class="mold-card-title">{{ rightTitle }}</h2>
            <span v-if="activeNode" class="mold-context-badge">
              <el-icon :size="13"><FolderOpened /></el-icon>
              当前分类：{{ activeNode[asideLabelField] || activeNode.name }}
              <button
                type="button"
                class="mold-badge-clear"
                @click="handleSelectAside(null)"
              >
                ×
              </button>
            </span>
          </div>
          <div class="flex items-center gap-2">
            <el-button type="primary" @click="openTableModal(null, false)">
              <el-icon class="mr-1"><Plus /></el-icon>
              新增
            </el-button>
            <el-button
              v-if="selectedData.length"
              type="danger"
              plain
              @click="handleBatchDelete"
            >
              批量删除 ({{ selectedData.length }})
            </el-button>
            <el-tooltip content="刷新列表" placement="top" :show-after="300">
              <el-button circle @click="runSearch(false)">
                <el-icon><Refresh /></el-icon>
              </el-button>
            </el-tooltip>
          </div>
        </div>

        <MoldTable
          :columns="columns"
          :data="tableData"
          :page="page"
          :loading="tableLoading"
          @selection-change="onSelect"
          @page-change="onPageChange"
          @page-size-change="onPageSizeChange"
          @view="(row) => openTableModal(row, true)"
          @edit="(row) => openTableModal(row, false)"
          @delete="handleDeleteRow"
        />
      </section>
    </div>

    <!-- Aside Form Dialog -->
    <MoldDialog
      v-model="asideModal.visible"
      :title="asideModal.title"
      :loading="asideModal.loading"
      width="540px"
      @confirm="submitAsideForm"
      @cancel="asideCancel"
    >
      <MoldForm
        ref="asideFormRef"
        v-model="asideFormData"
        :items="asideFormItems"
        :rules="asideFormRules"
        :columns="1"
      />
    </MoldDialog>

    <!-- Right Table Form Dialog -->
    <MoldDialog
      v-model="tableModal.visible"
      :title="tableModal.title"
      :loading="tableModal.loading"
      :readonly="tableModal.readonly"
      @confirm="submitTableForm"
      @cancel="tableCancel"
    >
      <MoldForm
        ref="tableFormRef"
        v-model="tableFormData"
        :items="formItems"
        :rules="formRules"
        :disabled="tableModal.readonly"
      />
    </MoldDialog>
  </div>
</template>

<style scoped>
.mold-lr-page {
  flex: 1;
  min-height: 460px;
  display: flex;
  gap: 14px;
  overflow: hidden;
}

.mold-lr-main {
  flex: 1;
  min-width: 0;
  min-height: 0;
  display: flex;
  flex-direction: column;
  gap: 14px;
}

.mold-filter-card {
  flex-shrink: 0;
  padding: 14px 18px;
}

.mold-table-card {
  flex: 1;
  min-height: 0;
  padding: 16px 18px 12px;
  display: flex;
  flex-direction: column;
  overflow: hidden;
}

.mold-card-toolbar {
  flex-shrink: 0;
  display: flex;
  align-items: center;
  justify-content: space-between;
  gap: 12px;
  margin-bottom: 12px;
}

.mold-card-title {
  margin: 0;
  font-size: 15px;
  font-weight: 600;
  color: var(--mold-text);
}

.mold-context-badge {
  display: inline-flex;
  align-items: center;
  gap: 6px;
  padding: 3px 10px;
  border-radius: 999px;
  background: var(--mold-primary-soft);
  border: 1px solid var(--mold-primary-border);
  color: var(--mold-primary);
  font-size: 12px;
  font-weight: 500;
}

.mold-badge-clear {
  border: none;
  background: transparent;
  color: inherit;
  cursor: pointer;
  font-size: 14px;
  line-height: 1;
  padding: 0 2px;
}
</style>
