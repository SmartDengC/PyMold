<script setup>
import { ref } from "vue";

const props = defineProps({
  modelValue: { type: Object, required: true },
  items: { type: Array, default: () => [] },
  rules: { type: Object, default: () => ({}) },
  disabled: { type: Boolean, default: false },
  inline: { type: Boolean, default: false },
  columns: { type: Number, default: 2 },
});

const emit = defineEmits(["update:modelValue", "submit"]);
const formRef = ref(null);

const updateField = (key, val) => {
  emit("update:modelValue", { ...props.modelValue, [key]: val });
};

const isFullSpan = (item) => item.type === "textarea" || item.span === 24;

defineExpose({
  validate: () => formRef.value?.validate(),
  resetFields: () => formRef.value?.resetFields(),
  clearValidate: () => formRef.value?.clearValidate(),
});
</script>

<template>
  <el-form
    ref="formRef"
    :model="modelValue"
    :rules="rules"
    :disabled="disabled"
    :inline="inline"
    :label-position="inline ? 'left' : 'top'"
    class="mold-form"
    :class="{ 'mold-form--inline': inline, 'mold-form--grid': !inline }"
    @submit.prevent="emit('submit')"
  >
    <div v-if="!inline" class="mold-form-grid" :style="{ '--mold-cols': columns }">
      <el-form-item
        v-for="item in items"
        :key="item.key"
        :label="item.label"
        :prop="item.key"
        :class="{ 'mold-form-item--full': isFullSpan(item) }"
      >
        <el-select
          v-if="item.type === 'select'"
          :model-value="modelValue[item.key]"
          :placeholder="item.placeholder || `请选择${item.label}`"
          clearable
          filterable
          class="mold-u-w-full"
          v-bind="item.attrs"
          @update:model-value="updateField(item.key, $event)"
        >
          <el-option
            v-for="opt in item.options || []"
            :key="opt.value"
            :label="opt.label"
            :value="opt.value"
          />
        </el-select>

        <el-input-number
          v-else-if="item.type === 'inputNumber'"
          :model-value="modelValue[item.key]"
          controls-position="right"
          class="mold-u-w-full"
          v-bind="item.attrs"
          @update:model-value="updateField(item.key, $event)"
        />

        <el-date-picker
          v-else-if="item.type === 'datePicker'"
          :model-value="modelValue[item.key]"
          type="date"
          value-format="YYYY-MM-DD"
          :placeholder="item.placeholder || `请选择${item.label}`"
          class="mold-u-w-full"
          v-bind="item.attrs"
          @update:model-value="updateField(item.key, $event)"
        />

        <el-radio-group
          v-else-if="item.type === 'radio'"
          :model-value="modelValue[item.key]"
          v-bind="item.attrs"
          @update:model-value="updateField(item.key, $event)"
        >
          <el-radio v-for="opt in item.options || []" :key="opt.value" :value="opt.value">
            {{ opt.label }}
          </el-radio>
        </el-radio-group>

        <el-switch
          v-else-if="item.type === 'switch'"
          :model-value="modelValue[item.key]"
          v-bind="item.attrs"
          @update:model-value="updateField(item.key, $event)"
        />

        <el-input
          v-else-if="item.type === 'textarea'"
          type="textarea"
          :rows="3"
          :model-value="modelValue[item.key]"
          :placeholder="item.placeholder || `请输入${item.label}`"
          v-bind="item.attrs"
          @update:model-value="updateField(item.key, $event)"
        />

        <el-input
          v-else
          :model-value="modelValue[item.key]"
          :placeholder="item.placeholder || `请输入${item.label}`"
          clearable
          v-bind="item.attrs"
          @update:model-value="updateField(item.key, $event)"
        />
      </el-form-item>
    </div>

    <template v-else>
      <el-form-item v-for="item in items" :key="item.key" class="mold-inline-item">
        <el-select
          v-if="item.type === 'select'"
          :model-value="modelValue[item.key]"
          :placeholder="item.placeholder || item.label"
          clearable
          filterable
          style="width: 156px"
          @update:model-value="
            updateField(item.key, $event);
            emit('submit');
          "
        >
          <el-option
            v-for="opt in item.options || []"
            :key="opt.value"
            :label="opt.label"
            :value="opt.value"
          />
        </el-select>

        <el-input
          v-else
          :model-value="modelValue[item.key]"
          :placeholder="item.placeholder || `请输入${item.label || '关键字'}`"
          clearable
          style="width: 220px"
          @update:model-value="updateField(item.key, $event)"
          @keyup.enter="emit('submit')"
          @clear="emit('submit')"
        >
          <template v-if="item.key === 'keyword'" #prefix>
            <el-icon class="mold-search-icon"><Search /></el-icon>
          </template>
        </el-input>
      </el-form-item>
      <slot name="actions" />
    </template>
  </el-form>
</template>

<style scoped>
.mold-form-grid {
  display: grid;
  grid-template-columns: repeat(var(--mold-cols, 2), minmax(0, 1fr));
  gap: 2px 18px;
}

.mold-form-item--full {
  grid-column: 1 / -1;
}

.mold-form--inline {
  display: flex;
  flex-wrap: wrap;
  align-items: center;
  gap: 10px;
}

.mold-form--inline :deep(.el-form-item) {
  margin-right: 0;
  margin-bottom: 0;
}

.mold-form--grid :deep(.el-form-item__label) {
  font-size: 13px;
  font-weight: 500;
  color: var(--mold-text-secondary);
  padding-bottom: 4px;
  line-height: 1.3;
}

.mold-form--grid :deep(.el-input-number .el-input__inner) {
  text-align: left;
}

.mold-search-icon {
  color: var(--mold-text-muted);
}
</style>
