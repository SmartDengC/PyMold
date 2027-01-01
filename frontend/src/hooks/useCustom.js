import { ElMessage } from "element-plus";
import { onMounted, ref } from "vue";
import * as BaseApi from "../api/base";

const unwrap = (val) => (typeof val === "object" && val !== null && "value" in val ? val.value : val);

/**
 * 通用表格分页与 CRUD Hook
 */
export const useTable = (
  queryParams,
  service,
  methods = "customQuery",
  resKey = "records",
  pageSize = 20,
) => {
  const data = ref([]);
  const selectedData = ref([]);
  const currentData = ref(null);
  const page = ref({
    pageNum: 1,
    pageSize,
    total: 0,
  });
  const loading = ref(false);

  const query = async (initPage = true) => {
    loading.value = true;
    if (initPage) {
      page.value.pageNum = 1;
    }

    try {
      const extra = typeof queryParams === "function" ? queryParams() : unwrap(queryParams) || {};
      const params = {
        pageBy: {
          pageNum: page.value.pageNum,
          pageSize: page.value.pageSize,
        },
        ...extra,
      };
      const resolvedService = unwrap(service);
      const resolvedMethod = unwrap(methods);
      const payload = resolvedMethod === "customQuery" ? { queryBody: params } : params;

      const res = await BaseApi.invoke(resolvedService, resolvedMethod, payload);
      const result = res ? (Array.isArray(res) ? res : res?.[resKey]) : [];
      data.value = Array.isArray(result) ? result : [];
      page.value.total = res?.totalRecord != null ? Number(res.totalRecord) : data.value.length;

      // 当前页被删空时自动回退到上一页
      if (data.value.length === 0 && page.value.total > 0 && page.value.pageNum > 1) {
        page.value.pageNum = Math.ceil(page.value.total / page.value.pageSize);
        return await query(false);
      }

      if (currentData.value) {
        const matched = data.value.find((item) => item.id === currentData.value.id);
        currentData.value = matched || null;
      }
      return res;
    } finally {
      loading.value = false;
    }
  };

  const remove = async (info, _method = "deleteBatch", isQuery = true) => {
    let method = _method;
    let payload;
    if (info === "batch") {
      const ids = selectedData.value.map((row) => row.id);
      if (!ids.length) {
        ElMessage.warning("请先勾选需要删除的记录");
        return false;
      }
      payload = { ids };
    } else {
      method = _method === "deleteBatch" ? "delete" : _method;
      payload = typeof info === "object" ? info : { id: info };
    }

    await BaseApi.invoke(unwrap(service), method, payload);
    ElMessage.success("删除成功");
    selectedData.value = [];
    if (isQuery) {
      await query(false);
    }
    return true;
  };

  const onSelect = (rows) => {
    selectedData.value = rows || [];
  };

  const onCurrentChange = (current) => {
    currentData.value = current || null;
  };

  const onPageChange = async (current) => {
    page.value.pageNum = current;
    await query(false);
  };

  const onPageSizeChange = async (size) => {
    page.value.pageSize = size;
    await query(true);
  };

  const reset = () => {
    data.value = [];
    page.value = { pageNum: 1, pageSize, total: 0 };
    selectedData.value = [];
    currentData.value = null;
    loading.value = false;
  };

  return {
    tableData: data,
    selectedData,
    page,
    loading,
    currentData,
    query,
    remove,
    onSelect,
    onCurrentChange,
    onPageChange,
    onPageSizeChange,
    reset,
  };
};

/**
 * 通用弹窗表单提交 Hook
 */
export const useModalForm = (service, methods = "saveData") => {
  const modal = ref({
    visible: false,
    title: "",
    loading: false,
    readonly: false,
  });

  const submit = async (params, _method) => {
    if (modal.value.loading) return null;
    modal.value.loading = true;
    const method = _method || methods;
    try {
      const payload = method === "saveData" ? { obj: params } : params;
      const res = await BaseApi.invoke(unwrap(service), method, payload, "保存成功");
      modal.value.visible = false;
      return res;
    } finally {
      modal.value.loading = false;
    }
  };

  const open = (info, view = false, customTitle = "") => {
    const isEdit = Boolean(typeof info === "object" && info !== null ? info.id : info);
    modal.value = {
      visible: true,
      title: customTitle || (view ? "查看详情" : isEdit ? "编辑记录" : "新增记录"),
      loading: false,
      readonly: Boolean(view),
    };
  };

  const cancel = () => {
    modal.value.visible = false;
  };

  return { modal, submit, cancel, open };
};

/**
 * 左侧树/列表侧边栏数据 Hook
 */
export const useAside = (
  type,
  service,
  methods = null,
  queryParams = {},
  resKey = "records",
  isInit = true,
) => {
  const asideData = ref([]);
  const loading = ref(false);

  const normalizeTree = (nodes) =>
    (nodes || []).map((item) => ({
      ...item,
      title: item.name ?? item.title ?? String(item.id),
      children: Array.isArray(item.children) ? normalizeTree(item.children) : [],
    }));

  const query = async (dataHandler = null) => {
    const resolvedMethod = methods || (type === "tree" ? "getTrees" : "getAll");
    loading.value = true;
    try {
      const params = typeof queryParams === "function" ? queryParams() : unwrap(queryParams) || {};
      const res = await BaseApi.invoke(unwrap(service), resolvedMethod, params);
      const rawList = Array.isArray(res) ? res : Array.isArray(res?.[resKey]) ? res[resKey] : [];

      if (typeof dataHandler === "function") {
        asideData.value = dataHandler(rawList);
      } else if (type === "tree") {
        asideData.value = normalizeTree(rawList);
      } else {
        asideData.value = rawList;
      }
      return asideData.value;
    } finally {
      loading.value = false;
    }
  };

  if (isInit) {
    onMounted(() => {
      query();
    });
  }

  return { asideData, asideQuery: query, loading };
};

/**
 * 下拉选项数据 Hook
 */
export const useSelect = (
  service,
  methods = "getSelectItems",
  queryParams = { labelField: "name", valueField: "id" },
  isInit = true,
  resKey = "records",
) => {
  const data = ref([]);
  const loading = ref(false);

  const getData = async (params = {}) => {
    loading.value = true;
    try {
      const res = await BaseApi.invoke(unwrap(service), methods, {
        ...queryParams,
        ...params,
      });
      const result = Array.isArray(res) ? res : res?.[resKey];
      data.value = Array.isArray(result) ? result : [];
      return data.value;
    } finally {
      loading.value = false;
    }
  };

  if (isInit) {
    onMounted(() => {
      getData();
    });
  }

  return { data, getData, loading };
};
