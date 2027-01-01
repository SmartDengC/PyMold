import { invoke } from "../api/base";

/**
 * 字段唯一性异步校验（调用后端 POST /{service}/exist）
 * @param {string} field 校验字段名（camelCase）
 * @param {string} invokeUrl 服务前缀
 * @param {import('vue').Ref<number|string|null>} id 当前编辑记录的 id Ref（新增为 null）
 * @param {object|Function} otherFields 联合唯一附带字段
 * @param {boolean} isUnique 是否启用校验
 * @param {string} tips 冲突提示文案
 */
export const useValidateUnique = (
  field,
  invokeUrl,
  id,
  otherFields = {},
  isUnique = true,
  tips = "当前值已存在",
) => {
  return async (_rule, value, callback) => {
    if (!isUnique) return callback();
    if (value === undefined || value === null || String(value).trim() === "") {
      return callback();
    }

    try {
      const fields = typeof otherFields === "function" ? otherFields() : otherFields;
      const exists = await invoke(
        invokeUrl,
        "exist",
        {
          obj: {
            id: id?.value ?? null,
            [field]: value,
            ...fields,
          },
        },
        false,
        false,
      );
      if (exists) {
        callback(new Error(tips));
      } else {
        callback();
      }
    } catch {
      callback();
    }
  };
};
