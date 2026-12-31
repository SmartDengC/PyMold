/**
 * 根据搜索栏配置与输入值构建后端标准 QueryBody（不含 pageBy，由 useTable 自动注入）
 */
export function buildQueryPayload(searchItems = [], formData = {}, defaultKeywordFields = [], extraConditions = []) {
  const conditions = [...extraConditions];
  let keyword = "";
  let keywordFields = [...defaultKeywordFields];

  for (const item of searchItems) {
    const val = formData[item.key];
    if (item.key === "keyword") {
      if (val !== undefined && val !== null && String(val).trim() !== "") {
        keyword = String(val).trim();
        if (Array.isArray(item.keywordFields) && item.keywordFields.length) {
          keywordFields = item.keywordFields;
        }
      }
      continue;
    }

    if (val === undefined || val === null || val === "") {
      continue;
    }

    conditions.push({
      field: item.key,
      type: item.operator || (item.type === "input" ? "like" : "eq"),
      value: val,
    });
  }

  return {
    keyword: keyword || null,
    keywordFields,
    conditions,
  };
}

/**
 * 状态/枚举展示色调映射
 */
const POSITIVE_VALUES = new Set(["ACTIVE", "RUNNING", "YES", "1", "ENABLED", "FINISHED"]);
const WARNING_VALUES = new Set(["DRAFT", "IDLE", "MAINTENANCE", "PENDING", "SEMI"]);
const DANGER_VALUES = new Set(["DISABLED", "STOPPED", "ERROR", "NO", "0"]);

export function getOptionMeta(options, value) {
  if (!Array.isArray(options) || !options.length) return null;
  const matched = options.find((opt) => String(opt.value) === String(value));
  if (!matched) return null;
  const upper = String(value).toUpperCase();
  let tone = "neutral";
  if (POSITIVE_VALUES.has(upper)) tone = "success";
  else if (WARNING_VALUES.has(upper)) tone = "warning";
  else if (DANGER_VALUES.has(upper)) tone = "danger";
  else tone = "primary";
  return { label: matched.label, tone };
}
