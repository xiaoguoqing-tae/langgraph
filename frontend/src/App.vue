<script setup>
import { Menu, Settings2 } from "lucide-vue-next";
import { onMounted, ref, watch } from "vue";
import { RouterView, useRoute, useRouter } from "vue-router";
import StageHeader from "./components/StageHeader.vue";
import StatusPanel from "./components/StatusPanel.vue";
import WorkflowSidebar from "./components/WorkflowSidebar.vue";
import { useWorkflowStore } from "./stores/workflow";

const store = useWorkflowStore();
const route = useRoute();
const router = useRouter();
const settingsOpen = ref(false);
const workflowOpen = ref(false);
onMounted(() => store.loadConfig());

watch(
  [() => route.name, () => store.run],
  ([routeName, run]) => {
    const routeIsAvailable = {
      trends: Boolean(run?.trend_types?.length),
      notes: Boolean(run?.candidate_notes?.length),
      compose: Boolean(run?.draft),
      review: Boolean(run?.draft && run?.review),
    }[routeName];
    if (routeIsAvailable === false) router.replace("/setup");
  },
  { immediate: true },
);
</script>

<template>
  <div class="app-frame">
    <WorkflowSidebar :mobile-open="workflowOpen" @open-settings="settingsOpen = true" @close="workflowOpen = false" />
    <main class="main-column">
      <div class="mobile-topbar">
        <button class="mobile-brand" aria-label="打开创作流程" @click="workflowOpen = true"><Menu :size="18" /><strong>爆款工坊</strong></button>
        <button class="icon-button" title="模型与连接" aria-label="模型与连接" @click="settingsOpen = true"><Settings2 :size="19" /></button>
      </div>
      <StageHeader />
      <div v-if="store.config && !store.isReady" class="connection-notice" role="status"><strong>真实服务尚未就绪</strong><span>{{ store.readinessIssues.join("；") }}</span></div>
      <div v-if="store.error" class="global-error" role="alert">{{ store.error }}</div>
      <RouterView />
    </main>
    <StatusPanel :open="settingsOpen" @close="settingsOpen = false" />
    <button v-if="workflowOpen" class="workflow-backdrop" aria-label="关闭流程遮罩" @click="workflowOpen = false"></button>
    <div v-if="store.loading" class="loading-overlay" aria-live="polite" aria-busy="true">
      <div class="loading-panel"><span class="loading-spinner"></span><strong>{{ store.loadingLabel }}</strong><p>流程状态会自动保存，请不要重复操作。</p></div>
    </div>
  </div>
</template>
