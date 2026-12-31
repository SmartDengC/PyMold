export default {
  path: "/process-route",
  name: "ProcessRoute",
  component: () => import("@/views/process_route/index.vue"),
  meta: {
    title: "工艺路线",
    icon: "Connection",
    order: 30,
    layout: "tb",
    description: "工艺路线管理",
  },
};
