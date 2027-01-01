import "./styles/tokens.css";
import "./styles/global.css";

import SinglePage from "./templates/SinglePage.vue";
import LrPage from "./templates/LrPage.vue";
import TbPage from "./templates/TbPage.vue";

import MoldDialog from "./components/MoldDialog.vue";
import MoldForm from "./components/MoldForm.vue";
import MoldTable from "./components/MoldTable.vue";
import MoldTreeAside from "./components/MoldTreeAside.vue";

import { useAside, useModalForm, useSelect, useTable } from "./hooks/useCustom";
import { useValidateUnique } from "./hooks/useRule";
import { invoke } from "./api/base";
import { configurePyMold, get, getPyMoldConfig, post } from "./utils/request";
import { buildQueryPayload, getOptionMeta } from "./utils/query";

export {
  // Page templates
  SinglePage,
  LrPage,
  TbPage,
  // Reusable UI components
  MoldDialog,
  MoldForm,
  MoldTable,
  MoldTreeAside,
  // Composables
  useTable,
  useModalForm,
  useAside,
  useSelect,
  useValidateUnique,
  // RPC & HTTP client configuration
  invoke,
  post,
  get,
  configurePyMold,
  getPyMoldConfig,
  // Query helpers
  buildQueryPayload,
  getOptionMeta,
};

const components = {
  SinglePage,
  LrPage,
  TbPage,
  MoldDialog,
  MoldForm,
  MoldTable,
  MoldTreeAside,
};

export default {
  install(app, options) {
    if (options) {
      configurePyMold(options);
    }
    for (const [name, comp] of Object.entries(components)) {
      app.component(name, comp);
    }
  },
};
