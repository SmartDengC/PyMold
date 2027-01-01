<script setup>
defineProps({
  modelValue: { type: Boolean, default: false },
  title: { type: String, default: "" },
  width: { type: String, default: "620px" },
  loading: { type: Boolean, default: false },
  readonly: { type: Boolean, default: false },
});

const emit = defineEmits(["update:modelValue", "confirm", "cancel"]);

const close = () => {
  emit("update:modelValue", false);
  emit("cancel");
};
</script>

<template>
  <el-dialog
    :model-value="modelValue"
    :title="title"
    :width="width"
    :close-on-click-modal="false"
    destroy-on-close
    class="mold-dialog"
    @update:model-value="emit('update:modelValue', $event)"
  >
    <slot />
    <template #footer>
      <div class="mold-dialog-footer">
        <el-button @click="close">{{ readonly ? "关闭" : "取消" }}</el-button>
        <el-button
          v-if="!readonly"
          type="primary"
          :loading="loading"
          @click="emit('confirm')"
        >
          保存提交
        </el-button>
      </div>
    </template>
  </el-dialog>
</template>

<style scoped>
.mold-dialog-footer {
  display: flex;
  align-items: center;
  justify-content: flex-end;
  gap: 8px;
}
</style>
