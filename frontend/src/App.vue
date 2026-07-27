<script setup>
import { Menu, Settings2 } from "lucide-vue-next";
import { onMounted, ref } from "vue";
import { RouterView } from "vue-router";
import StageHeader from "./components/StageHeader.vue";
import StatusPanel from "./components/StatusPanel.vue";
import WorkflowSidebar from "./components/WorkflowSidebar.vue";
import { useWorkflowStore } from "./stores/workflow";

const store = useWorkflowStore();
const settingsOpen = ref(false);
const workflowOpen = ref(false);
onMounted(() => store.loadConfig());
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
      <div v-if="store.isDemo && store.run" class="demo-notice">当前为演示数据，用于验证完整交互；切换到 MCP 后将展示真实笔记和指标。</div>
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
