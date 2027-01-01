import { ElMessage } from "element-plus";
import { post } from "../utils/request";

/**
 * PyMold 统一 RPC 调用入口（兼容 POST /{service}/{method} 协议）
 * @param {string} service 服务前缀（如 "MaterialDict"）
 * @param {string} method 方法名（如 "customQuery"、"saveData"、"exist"）
 * @param {object} params 请求体参数
 * @param {string|boolean} msg 成功提示文案（传 true 使用后端返回 message）
 * @param {boolean} errMsg 是否在业务报错时自动弹出错误提示
 * @param {number} [timeout] 可选超时时间
 */
export async function invoke(service, method, params = {}, msg = false, errMsg = true, timeout) {
  let url = service || "";
  let action = method || "";
  if (url && !url.startsWith("/")) url = `/${url}`;
  if (action && !action.startsWith("/")) action = `/${action}`;

  const result = await post(`${url}${action}`, params, {}, timeout ? { timeout } : {});
  if (result?.code === "OK") {
    if (msg) {
      ElMessage.success({
        message: typeof msg === "string" ? msg.replace("$msg", result.message || "操作成功") : result.message || "操作成功",
      });
    }
    return result.data;
  }

  const errorMessage = result?.message || "操作失败";
  if (errMsg) {
    ElMessage.error({ message: errorMessage });
  }
  return Promise.reject(new Error(errorMessage));
}
