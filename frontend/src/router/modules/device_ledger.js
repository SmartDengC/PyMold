export default {
  path: "/device-ledger",
  name: "DeviceCategory",
  component: () => import("@/views/device_ledger/index.vue"),
  meta: {
    title: "设备台账",
    icon: "Cpu",
    order: 20,
    layout: "lr",
    description: "设备台账管理",
  },
};
