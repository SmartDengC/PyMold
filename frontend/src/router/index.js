import { createRouter, createWebHistory } from "vue-router";
import AppLayout from "@/layout/AppLayout.vue";

// 自动扫描加载 src/router/modules/*.js，支持 pymold gen 一键生成即挂载
const moduleFiles = import.meta.glob("./modules/*.js", { eager: true });

export const dynamicRoutes = Object.values(moduleFiles)
  .map((mod) => mod.default)
  .filter(Boolean)
  .sort((a, b) => (a.meta?.order ?? 100) - (b.meta?.order ?? 100));

const routes = [
  {
    path: "/",
    component: AppLayout,
    redirect: "/overview",
    children: [
      {
        path: "/overview",
        name: "Overview",
        component: () => import("@/views/OverviewView.vue"),
        meta: {
          title: "工作台概览",
          icon: "Odometer",
          order: 0,
          layout: "overview",
          description: "PyMold 标准表驱动全栈工作台",
        },
      },
      ...dynamicRoutes,
    ],
  },
  {
    path: "/:pathMatch(.*)*",
    redirect: "/overview",
  },
];

const router = createRouter({
  history: createWebHistory(),
  routes,
});

router.afterEach((to) => {
  const title = to.meta?.title;
  document.title = title ? `${title} · PyMold` : "PyMold";
});

export default router;
