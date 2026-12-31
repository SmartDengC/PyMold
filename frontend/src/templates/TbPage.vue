<script setup>
import { ElMessage, ElMessageBox } from "element-plus";
import { nextTick, onMounted, ref } from "vue";
import MoldDialog from "@/components/MoldDialog.vue";
import MoldForm from "@/components/MoldForm.vue";
import MoldTable from "@/components/MoldTable.vue";
import { useModalForm, useTable } from "@/hooks/useCustom";
import { buildQueryPayload } from "@/utils/query";

const props = defineProps({
  title: { type: String, required: true },
  topTitle: { type: String, default: "主表数据" },
  bottomTitle: { type: String, default: "关联子表" },
  topService: { type: String, required: true },
  bottomService: { type: String, required: true },
  foreignKey: { type: String, required: true },
  topLabelField: { type: String, default: "name" },
  topSearchItems: { type: Array, default: () => [] },
  topKeywordFields: { type: Array, default: () => [] },
  topColumns: { type: Array, required: true },
  topFormItems: { type: Array, required: true },
  topDefaultForm: { type: Object, default: () => ({}) },
  topFormRules: { type: Object, default: () => ({}) },
  bottomSearchItems: { type: Array, default: () => [] },
  bottomKeywordFields: { type: Array, default: () => [] },
  bottomColumns: { type: Array, required: true },
  bottomFormItems: { type: Array, required: true },
  bottomDefaultForm: { type: Object, default: () => ({}) },
  bottomFormRules: { type: Object, default: () => ({}) },
});

const emit = defineEmits(["open-top-form", "open-bottom-form"]);

// ---- Top Master Table ----
const topTableRef = ref(null);
const topSearchForm = ref({});
const topQueryParams = ref({});
const activeMaster = ref(null);

const {
  tableData: topData,
  selectedData: topSelected,
  page: topPage,
  loading: topLoading,
  query: topQuery,
  remove: topRemove,
  onSelect: topOnSelect,
  onPageChange: topOnPageChange,
  onPageSizeChange: topOnPageSizeChange,
} = useTable(topQueryParams, props.topService, "customQuery", "records", 10);

const runTopSearch = async (initPage = true) => {
  topQueryParams.value = buildQueryPayload(
    props.topSearchItems,
    topSearchForm.value,
    props.topKeywordFields,
  );
  await topQuery(initPage);

  // Maintain active master row or auto-select first row
  const stillExists =
    activeMaster.value && topData.value.find((row) => row.id === activeMaster.value.id);
  const nextMaster = stillExists || topData.value[0] || null;
  activeMaster.value = nextMaster;
  nextTick(() => topTableRef.value?.setCurrentRow(nextMaster));
  if (nextMaster) {
    await runBottomSearch(true);
  } else {
    bottomReset();
  }
};

const resetTopSearch = async () => {
  topSearchForm.value = {};
  await runTopSearch(true);
};

const handleMasterRowChange = async (row) => {
  if (!row) return;
  if (activeMaster.value?.id === row.id) return;
  activeMaster.value = row;
  await runBottomSearch(true);
};

// Top Modal
const topFormRef = ref(null);
const topFormData = ref({ ...props.topDefaultForm });
const {
  modal: topModal,
  submit: topSubmit,
  cancel: topCancel,
  open: topOpen,
} = useModalForm(props.topService);

const openTopModal = (row = null, view = false) => {
  const isRow = row && typeof row === "object" && "id" in row;
  emit("open-top-form", isRow ? row : null);
  topOpen(isRow ? row : null, view);
  topFormData.value = isRow ? { ...props.topDefaultForm, ...row } : { ...props.topDefaultForm };
  nextTick(() => topFormRef.value?.clearValidate());
};

const submitTopForm = async () => {
  const valid = await topFormRef.value?.validate().catch(() => false);
  if (!valid) return;
  const saved = await topSubmit(topFormData.value);
  if (saved) {
    await runTopSearch(false);
  }
};

const handleDeleteTop = (row) => {
  ElMessageBox.confirm(
    `删除主记录「${row[props.topLabelField] || row.code || row.id}」将同步级联删除其关联子表记录，确认继续？`,
    "级联删除确认",
    {
      type: "warning",
      confirmButtonText: "确认删除",
      cancelButtonText: "取消",
    },
  )
    .then(async () => {
      await topRemove(row, "delete", false);
      if (activeMaster.value?.id === row.id) {
        activeMaster.value = null;
      }
      await runTopSearch(false);
    })
    .catch(() => {});
};

const handleBatchDeleteTop = () => {
  ElMessageBox.confirm(
    `确认批量删除已勾选的 ${topSelected.value.length} 条主记录及其关联子表数据？`,
    "批量级联删除",
    {
      type: "warning",
      confirmButtonText: "确认删除",
      cancelButtonText: "取消",
    },
  )
    .then(async () => {
      await topRemove("batch", "deleteBatch", false);
      activeMaster.value = null;
      await runTopSearch(false);
    })
    .catch(() => {});
};

// ---- Bottom Detail Table ----
const bottomSearchForm = ref({});
const bottomQueryParams = ref({});

const {
  tableData: bottomData,
  selectedData: bottomSelected,
  page: bottomPage,
  loading: bottomLoading,
  query: bottomQuery,
  remove: bottomRemove,
  onSelect: bottomOnSelect,
  onPageChange: bottomOnPageChange,
  onPageSizeChange: bottomOnPageSizeChange,
  reset: bottomReset,
} = useTable(bottomQueryParams, props.bottomService, "customQuery", "records", 10);

const runBottomSearch = async (initPage = true) => {
  if (!activeMaster.value) {
    bottomReset();
    return;
  }
  bottomQueryParams.value = buildQueryPayload(
    props.bottomSearchItems,
    bottomSearchForm.value,
    props.bottomKeywordFields,
    [{ field: props.foreignKey, type: "eq", value: activeMaster.value.id }],
  );
  await bottomQuery(initPage);
};

const resetBottomSearch = async () => {
  bottomSearchForm.value = {};
  await runBottomSearch(true);
};

// Bottom Modal
const bottomFormRef = ref(null);
const bottomFormData = ref({ ...props.bottomDefaultForm });
const {
  modal: bottomModal,
  submit: bottomSubmit,
  cancel: bottomCancel,
  open: bottomOpen,
} = useModalForm(props.bottomService);

const openBottomModal = (row = null, view = false) => {
  const isRow = row && typeof row === "object" && "id" in row;
  if (!isRow && !activeMaster.value) {
    ElMessage.warning(`请先在上方「${props.topTitle}」选择一条主记录`);
    return;
  }
  emit("open-bottom-form", isRow ? row : null);
  bottomOpen(isRow ? row : null, view);
  bottomFormData.value = isRow
    ? { ...props.bottomDefaultForm, ...row }
    : { ...props.bottomDefaultForm, [props.foreignKey]: activeMaster.value.id };
  nextTick(() => bottomFormRef.value?.clearValidate());
};

const submitBottomForm = async () => {
  const valid = await bottomFormRef.value?.validate().catch(() => false);
  if (!valid) return;
  const saved = await bottomSubmit(bottomFormData.value);
  if (saved) {
    await runBottomSearch(false);
  }
};

const handleDeleteBottom = (row) => {
  ElMessageBox.confirm(`确认删除明细「${row.stepName || row.name || row.id}」？`, "删除确认", {
    type: "warning",
    confirmButtonText: "确认删除",
    cancelButtonText: "取消",
  })
    .then(() => bottomRemove(row))
    .catch(() => {});
};

onMounted(() => {
  runTopSearch(true);
});
</script>

<template>
  <div class="mold-tb-page">
    <!-- Top Master Card -->
    <section class="mold-card mold-panel">
      <div class="mold-panel-header">
        <div class="flex items-center gap-3 flex-wrap">
          <h2 class="mold-panel-title">{{ topTitle }}</h2>
          <span class="mold-panel-hint">点击任意主表行联动下方明细</span>
        </div>
        <div class="flex items-center gap-2 flex-wrap">
          <MoldForm
            v-if="topSearchItems.length"
            v-model="topSearchForm"
            :items="topSearchItems"
            inline
            @submit="runTopSearch(true)"
          >
            <template #actions>
              <el-button size="default" @click="runTopSearch(true)">查询</el-button>
              <el-button size="default" @click="resetTopSearch">重置</el-button>
            </template>
          </MoldForm>
          <el-button type="primary" @click="openTopModal(null, false)">
            <el-icon class="mr-1"><Plus /></el-icon>
            新增主记录
          </el-button>
          <el-button
            v-if="topSelected.length"
            type="danger"
            plain
            @click="handleBatchDeleteTop"
          >
            批量删除 ({{ topSelected.length }})
          </el-button>
        </div>
      </div>

      <MoldTable
        ref="topTableRef"
        :columns="topColumns"
        :data="topData"
        :page="topPage"
        :loading="topLoading"
        highlight-current-row
        @selection-change="topOnSelect"
        @current-change="handleMasterRowChange"
        @page-change="topOnPageChange"
        @page-size-change="topOnPageSizeChange"
        @view="(row) => openTopModal(row, true)"
        @edit="(row) => openTopModal(row, false)"
        @delete="handleDeleteTop"
      />
    </section>

    <!-- Bottom Detail Card -->
    <section class="mold-card mold-panel">
      <div class="mold-panel-header">
        <div class="flex items-center gap-2.5 flex-wrap">
          <h2 class="mold-panel-title">{{ bottomTitle }}</h2>
          <span v-if="activeMaster" class="mold-master-pill">
            <el-icon :size="13"><Link /></el-icon>
            {{ activeMaster[topLabelField] || activeMaster.code || `#${activeMaster.id}` }}
          </span>
          <span v-else class="mold-panel-hint">请先在上方选择主表记录</span>
        </div>
        <div class="flex items-center gap-2 flex-wrap">
          <MoldForm
            v-if="bottomSearchItems.length"
            v-model="bottomSearchForm"
            :items="bottomSearchItems"
            inline
            @submit="runBottomSearch(true)"
          >
            <template #actions>
              <el-button @click="runBottomSearch(true)">查询</el-button>
              <el-button @click="resetBottomSearch">重置</el-button>
            </template>
          </MoldForm>
          <el-button
            type="primary"
            plain
            :disabled="!activeMaster"
            @click="openBottomModal(null, false)"
          >
            <el-icon class="mr-1"><Plus /></el-icon>
            新增明细
          </el-button>
          <el-button
            v-if="bottomSelected.length"
            type="danger"
            plain
            @click="bottomRemove('batch')"
          >
            批量删除 ({{ bottomSelected.length }})
          </el-button>
        </div>
      </div>

      <MoldTable
        :columns="bottomColumns"
        :data="bottomData"
        :page="bottomPage"
        :loading="bottomLoading"
        @selection-change="bottomOnSelect"
        @page-change="bottomOnPageChange"
        @page-size-change="bottomOnPageSizeChange"
        @view="(row) => openBottomModal(row, true)"
        @edit="(row) => openBottomModal(row, false)"
        @delete="handleDeleteBottom"
      />
    </section>

    <!-- Top Form Dialog -->
    <MoldDialog
      v-model="topModal.visible"
      :title="topModal.title"
      :loading="topModal.loading"
      :readonly="topModal.readonly"
      @confirm="submitTopForm"
      @cancel="topCancel"
    >
      <MoldForm
        ref="topFormRef"
        v-model="topFormData"
        :items="topFormItems"
        :rules="topFormRules"
        :disabled="topModal.readonly"
      />
    </MoldDialog>

    <!-- Bottom Form Dialog -->
    <MoldDialog
      v-model="bottomModal.visible"
      :title="bottomModal.title"
      :loading="bottomModal.loading"
      :readonly="bottomModal.readonly"
      @confirm="submitBottomForm"
      @cancel="bottomCancel"
    >
      <MoldForm
        ref="bottomFormRef"
        v-model="bottomFormData"
        :items="bottomFormItems"
        :rules="bottomFormRules"
        :disabled="bottomModal.readonly"
      />
    </MoldDialog>
  </div>
</template>

<style scoped>
.mold-tb-page {
  flex: 1;
  min-height: 540px;
  display: flex;
  flex-direction: column;
  gap: 14px;
}

.mold-panel {
  flex: 1 1 0%;
  min-height: 255px;
  padding: 14px 18px 12px;
  display: flex;
  flex-direction: column;
  overflow: hidden;
}

.mold-panel-header {
  flex-shrink: 0;
  display: flex;
  align-items: center;
  justify-content: space-between;
  flex-wrap: wrap;
  gap: 12px;
  margin-bottom: 10px;
}

.mold-panel-title {
  margin: 0;
  font-size: 15px;
  font-weight: 600;
  color: var(--mold-text);
}

.mold-panel-hint {
  font-size: 12px;
  color: var(--mold-text-muted);
}

.mold-master-pill {
  display: inline-flex;
  align-items: center;
  gap: 5px;
  padding: 2px 10px;
  border-radius: 999px;
  font-size: 12px;
  font-weight: 500;
  color: var(--mold-primary);
  background: var(--mold-primary-soft);
  border: 1px solid var(--mold-primary-border);
}
</style>
