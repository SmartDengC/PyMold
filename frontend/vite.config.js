import { resolve } from "path";
import vue from "@vitejs/plugin-vue";
import { defineConfig } from "vite";

export default defineConfig({
  plugins: [vue()],
  build: {
    lib: {
      entry: resolve(__dirname, "src/index.js"),
      name: "PyMoldUI",
      formats: ["es", "cjs"],
      fileName: (format) => (format === "es" ? "pymold-ui.mjs" : "pymold-ui.cjs"),
      cssFileName: "style",
    },
    rollupOptions: {
      external: ["vue", "element-plus", "@element-plus/icons-vue", "axios"],
      output: {
        exports: "named",
        globals: {
          vue: "Vue",
          "element-plus": "ElementPlus",
          "@element-plus/icons-vue": "ElementPlusIconsVue",
          axios: "axios",
        },
      },
    },
    minify: "esbuild",
    emptyOutDir: true,
  },
});
