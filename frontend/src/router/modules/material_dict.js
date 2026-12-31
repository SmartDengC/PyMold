export default {
  path: "/material-dict",
  name: "MaterialDict",
  component: () => import("@/views/material_dict/index.vue"),
  meta: {
    title: "物料字典",
    icon: "Box",
    order: 10,
    layout: "single",
    description: "物料标准字典",
  },
};
