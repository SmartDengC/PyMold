<script setup>
import { ElMessage, ElMessageBox } from "element-plus";
import { nextTick, onMounted, ref } from "vue";
import MoldDialog from "../components/MoldDialog.vue";
import MoldForm from "../components/MoldForm.vue";
import MoldTable from "../components/MoldTable.vue";
import { useModalForm, useTable } from "../hooks/useCustom";
import { buildQueryPayload } from "../utils/query";

const props = defineProps({
  title: { type: String, required: true },
  subtitle: { type: String, default: "" },
  service: { type: String, required: true },
  searchItems: { type: Array, default: () => [] },
  keywordFields: { type: Array, default: () => [] },
  columns: { type: Array, required: true },
  formItems: { type: Array, required: true },
  defaultForm: { type: Object, default: () => ({}) },
  formRules: { type: Object, default: () => ({}) },
});

const emit = defineEmits(["open-form"]);

const searchForm = ref({});
const queryParams = ref({});

const {
  tableData,
  selectedData,
  page,
  loading,
  query,
  remove,
  onSelect,
  onPageChange,
  onPageSizeChange,
} = useTable(queryParams, props.service);

const runSearch = async (initPage = true) => {
  queryParams.value = buildQueryPayload(props.searchItems, searchForm.value, props.keywordFields);
  await query(initPage);
};

const resetSearch = async () => {
  searchForm.value = {};
  await runSearch(true);
};

// Modal form
const formRef = ref(null);
const formData = ref({ ...props.defaultForm });
const { modal, submit, cancel, open } = useModalForm(props.service);

const openFormModal = (row = null, view = false) => {
  const isRow = row && typeof row === "object" && "id" in row;
  emit("open-form", isRow ? row : null);
  open(isRow ? row : null, view);
  formData.value = isRow ? { ...props.defaultForm, ...row } : { ...props.defaultForm };
  nextTick(() => {
    formRef.value?.clearValidate();
  });
};

const handleSubmit = async () => {
  const valid = await formRef.value?.validate().catch(() => false);
  if (!valid) return;
  const saved = await submit(formData.value);
  if (saved) {
    await runSearch(false);
  }
};

const handleDelete = (row) => {
  ElMessageBox.confirm(`确认删除「${row.name || row.code || row.id}」？`, "删除确认", {
    type: "warning",
    confirmButtonText: "确认删除",
    cancelButtonText: "取消",
  })
    .then(() => remove(row))
    .catch(() => {});
};

const handleBatchDelete = () => {
  if (!selectedData.value.length) {
    ElMessage.warning("请先勾选需要删除的记录");
    return;
  }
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
  <div class="mold-page">
    <!-- Filter bar -->
    <section v-if="searchItems.length" class="mold-card mold-filter-card">
      <MoldForm v-model="searchForm" :items="searchItems" inline @submit="runSearch(true)">
        <template #actions>
          <div class="mold-u-row mold-u-ml-auto">
            <el-button type="primary" @click="runSearch(true)">
              <el-icon class="mold-u-mr-1"><Search /></el-icon>
              查询
            </el-button>
            <el-button @click="resetSearch">重置</el-button>
          </div>
        </template>
      </MoldForm>
    </section>

    <!-- Main data table card -->
    <section class="mold-card mold-table-card">
      <div class="mold-card-toolbar">
        <div>
          <h2 class="mold-card-title">{{ title }}</h2>
          <p v-if="subtitle" class="mold-card-subtitle">{{ subtitle }}</p>
        </div>
        <div class="mold-u-row">
          <el-button type="primary" @click="openFormModal(null, false)">
            <el-icon class="mold-u-mr-1"><Plus /></el-icon>
            新增
          </el-button>
          <el-button
            v-if="selectedData.length"
            type="danger"
            plain
            @click="handleBatchDelete"
          >
            <el-icon class="mold-u-mr-1"><Delete /></el-icon>
            批量删除 ({{ selectedData.length }})
          </el-button>
          <el-tooltip content="刷新列表" placement="top">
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
        :loading="loading"
        @selection-change="onSelect"
        @page-change="onPageChange"
        @page-size-change="onPageSizeChange"
        @view="(row) => openFormModal(row, true)"
        @edit="(row) => openFormModal(row, false)"
        @delete="handleDelete"
      />
    </section>

    <MoldDialog
      v-model="modal.visible"
      :title="modal.title"
      :loading="modal.loading"
      :readonly="modal.readonly"
      @confirm="handleSubmit"
      @cancel="cancel"
    >
      <MoldForm
        ref="formRef"
        v-model="formData"
        :items="formItems"
        :rules="formRules"
        :disabled="modal.readonly"
      />
    </MoldDialog>
  </div>
</template>

<style scoped>
.mold-page {
  flex: 1;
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
  min-height: 360px;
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

.mold-card-subtitle {
  margin: 2px 0 0;
  font-size: 12.5px;
  color: var(--mold-text-muted);
}
</style>
