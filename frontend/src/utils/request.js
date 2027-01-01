import axios from "axios";
import { ElMessage } from "element-plus";

const STORAGE_KEY = "pymold_comm_data";
const pendingControllers = new Map();

const defaultConfig = {
  baseURL: "/api",
  timeout: 60 * 1000,
  withCredentials: false,
  getCommData: () => {
    try {
      const raw = typeof localStorage !== "undefined" ? localStorage.getItem(STORAGE_KEY) : null;
      if (raw) {
        return raw;
      }
    } catch {
      // ignore storage access errors
    }
    return { userCode: "admin", userName: "管理员" };
  },
  getHeaders: null,
  onError: (message) => {
    ElMessage.error(message);
  },
};

const runtimeConfig = { ...defaultConfig };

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

function encodeCommDataHeader() {
  const raw = typeof runtimeConfig.getCommData === "function" ? runtimeConfig.getCommData() : null;
  if (!raw) {
    return encodeURIComponent(JSON.stringify({ userCode: "admin", userName: "管理员" }));
  }
  const serialized = typeof raw === "string" ? raw : JSON.stringify(raw);
  return encodeURIComponent(serialized);
}

const instance = axios.create({
  baseURL: runtimeConfig.baseURL,
  timeout: runtimeConfig.timeout,
  withCredentials: runtimeConfig.withCredentials,
});

/**
 * Configure the shared PyMold HTTP client from the host application (e.g. main.js).
 * @param {object} options
 * @param {string} [options.baseURL="/api"]
 * @param {number} [options.timeout=60000]
 * @param {boolean} [options.withCredentials=false]
 * @param {() => (object|string|null)} [options.getCommData]
 * @param {() => Record<string, string>} [options.getHeaders]
 * @param {(message: string, error: any) => void} [options.onError]
 */
export function configurePyMold(options = {}) {
  Object.assign(runtimeConfig, options);
  if (options.baseURL !== undefined) {
    instance.defaults.baseURL = options.baseURL;
  }
  if (options.timeout !== undefined) {
    instance.defaults.timeout = options.timeout;
  }
  if (options.withCredentials !== undefined) {
    instance.defaults.withCredentials = options.withCredentials;
  }
  return getPyMoldConfig();
}

export function getPyMoldConfig() {
  return { ...runtimeConfig };
}

instance.interceptors.request.use(
  (config) => {
    config.headers = config.headers || {};
    config.headers["X-Comm-Data"] = encodeCommDataHeader();

    if (typeof runtimeConfig.getHeaders === "function") {
      const extraHeaders = runtimeConfig.getHeaders();
      if (extraHeaders && typeof extraHeaders === "object") {
        Object.assign(config.headers, extraHeaders);
      }
    }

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
    const msg = serverMsg
      ? serverMsg
      : status
        ? `请求失败 (HTTP ${status})`
        : "无法连接后端服务，请确认 FastAPI 服务已启动";
    if (typeof runtimeConfig.onError === "function") {
      runtimeConfig.onError(msg, error);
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
