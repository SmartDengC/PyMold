import { defineStore } from "pinia";
import { ref } from "vue";

const STORAGE_KEY = "pymold_comm_data";

export const OPERATOR_PRESETS = [
  { userCode: "admin", userName: "管理员", role: "系统管理员" },
  { userCode: "engineer", userName: "林致远", role: "工艺/设备工程师" },
  { userCode: "qa", userName: "陈思琪", role: "质量检验员" },
];

function loadSavedOperator() {
  try {
    const raw = localStorage.getItem(STORAGE_KEY);
    if (raw) {
      const parsed = JSON.parse(raw);
      if (parsed?.userCode && parsed?.userName) {
        return parsed;
      }
    }
  } catch {
    // ignore storage errors
  }
  return OPERATOR_PRESETS[0];
}

export const useUserStore = defineStore("user", () => {
  const operator = ref(loadSavedOperator());

  const setOperator = (next) => {
    operator.value = next;
    try {
      localStorage.setItem(STORAGE_KEY, JSON.stringify(next));
    } catch {
      // ignore storage errors
    }
  };

  return {
    operator,
    setOperator,
  };
});
