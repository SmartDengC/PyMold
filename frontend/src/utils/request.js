import axios from "axios";
import { ElMessage } from "element-plus";

const STORAGE_KEY = "pymold_comm_data";
const pendingControllers = new Map();

function getRequestKey(config) {
  return `${(config.method || "post").toLowerCase()}:${config.url || ""}`;
}

function removePending(config) {
  const key = getRequestKey(config);
  const controller = pendingControllers.get(key);
  if (controller) {
    controller.abort();
    pendingControllers.delete(key);
  }
}

function readCommDataHeader() {
  try {
    const raw = localStorage.getItem(STORAGE_KEY);
    if (raw) {
      return encodeURIComponent(raw);
    }
  } catch {
    // ignore
  }
  return encodeURIComponent(JSON.stringify({ userCode: "admin", userName: "管理员" }));
}

const instance = axios.create({
  baseURL: import.meta.env.VITE_PROXY || "/api",
  timeout: 60 * 1000,
  withCredentials: false,
});

instance.interceptors.request.use(
  (config) => {
    config.headers = config.headers || {};
    config.headers["X-Comm-Data"] = readCommDataHeader();

    // Support optional duplicate-request cancellation via `params.cancel = true`
    if (config.data && typeof config.data === "object" && config.data.cancel) {
      const payload = { ...config.data };
      delete payload.cancel;
      config.data = payload;
      removePending(config);
      const controller = new AbortController();
      config.signal = controller.signal;
      pendingControllers.set(getRequestKey(config), controller);
    }

    return config;
  },
  (error) => Promise.reject(error),
);

instance.interceptors.response.use(
  (response) => {
    pendingControllers.delete(getRequestKey(response.config));
    if (response.config.responseType === "blob") {
      return { data: response.data, headers: response.headers };
    }
    return response.data;
  },
  (error) => {
    if (axios.isCancel(error)) {
      return Promise.reject(error);
    }
    const status = error?.response?.status;
    const serverMsg = error?.response?.data?.message;
    if (serverMsg) {
      ElMessage.error(serverMsg);
    } else if (status) {
      ElMessage.error(`请求失败 (HTTP ${status})`);
    } else {
      ElMessage.error("无法连接后端服务，请确认 FastAPI 服务已启动");
    }
    return Promise.reject(error);
  },
);

export const post = (url, data = {}, params = {}, config = {}) =>
  instance({
    method: "post",
    url,
    data,
    params,
    ...config,
  });

export const get = (url, params = {}, config = {}) =>
  instance({
    method: "get",
    url,
    params,
    ...config,
  });

export default instance;
