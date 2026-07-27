import { createRouter, createWebHistory } from "vue-router";
import AccountSetupView from "../views/AccountSetupView.vue";
import TrendTypesView from "../views/TrendTypesView.vue";
import NoteSelectionView from "../views/NoteSelectionView.vue";
import ContentGenerationView from "../views/ContentGenerationView.vue";
import ReviewExportView from "../views/ReviewExportView.vue";

export default createRouter({
  history: createWebHistory(),
  routes: [
    { path: "/", redirect: "/setup" },
    { path: "/setup", name: "setup", component: AccountSetupView, meta: { step: 1 } },
    { path: "/trends", name: "trends", component: TrendTypesView, meta: { step: 2 } },
    { path: "/notes", name: "notes", component: NoteSelectionView, meta: { step: 3 } },
    { path: "/compose", name: "compose", component: ContentGenerationView, meta: { step: 4 } },
    { path: "/review", name: "review", component: ReviewExportView, meta: { step: 5 } },
  ],
});
