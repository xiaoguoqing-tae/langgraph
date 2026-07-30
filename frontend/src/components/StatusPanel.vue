<script setup>
import { Cloud, Database, KeyRound, QrCode, RefreshCw, RotateCcw, Save, Settings2, X } from "lucide-vue-next";
import { reactive, ref, watch } from "vue";
import { useWorkflowStore } from "../stores/workflow";

defineProps({ open: Boolean });
const emit = defineEmits(["close"]);
const store = useWorkflowStore();
const form = reactive({ model: "", baseUrl: "", apiKey: "" });
const saved = ref(false);
const formError = ref("");

watch(
  () => store.config?.llm,
  (llm) => {
    if (!llm) return;
    form.model = llm.model || "";
    form.baseUrl = llm.base_url || "";
    form.apiKey = "";
  },
  { immediate: true },
);

async function saveConfig() {
  saved.value = false;
  formError.value = "";
  try {
    await store.saveLlmConfig({
      model: form.model,
      base_url: form.baseUrl,
      api_key: form.apiKey,
    });
    form.apiKey = "";
    saved.value = true;
    setTimeout(() => (saved.value = false), 1600);
  } catch (error) {
    formError.value = error.message || "内容模型配置保存失败";
  }
}

async function restoreEnv() {
  form.model = "";
  form.baseUrl = "";
  form.apiKey = "";
  await saveConfig();
}

function keyStatus() {
  if (store.config?.llm?.key_source === "custom") return "当前使用自定义 Key";
  if (store.config?.llm?.key_source === "env") return "Key 留空时使用 .env";
  return ".env 未配置 Key，请在此填写";
}
</script>

<template>
  <aside class="status-panel" :class="{ open }">
    <div class="status-title"><div><span>运行配置</span><small>连接状态与本次任务</small></div><button class="icon-button close-settings" title="关闭设置" aria-label="关闭设置" @click="emit('close')"><X :size="18" /></button></div>
    <section class="status-section">
      <div class="status-section-heading"><span class="status-icon mint"><Database :size="17" /></span><div><strong>小红书数据</strong><small>只读搜索与详情工具</small></div><span class="status-badge" :class="store.config?.login?.connected ? 'success' : 'danger'">{{ store.config?.login?.connected ? "已连接" : "未连接" }}</span></div>
      <div class="real-mode-row"><strong>真实 MCP</strong><span>未启用演示回退</span></div>
      <dl class="status-list"><div><dt>当前模式</dt><dd>{{ store.config?.source_mode || "检测中" }}</dd></div><div><dt>MCP 地址</dt><dd>{{ store.config?.mcp_url || "-" }}</dd></div></dl>
      <button v-if="store.config && !store.config.login?.connected" class="secondary-button login-button" @click="store.loadLoginQr"><QrCode :size="16" />获取登录二维码</button>
      <div v-if="store.loginQr?.img" class="login-qr"><img :src="store.loginQr.img" alt="小红书登录二维码" /><span>使用小红书 App 扫码后点击重新检测</span></div>
    </section>
    <section class="status-section">
      <div class="status-section-heading"><span class="status-icon pink"><Cloud :size="17" /></span><div><strong>内容模型</strong><small>生成标题、正文和审核</small></div><span class="status-badge" :class="store.config?.llm?.configured ? 'success' : 'danger'">{{ store.config?.llm?.configured ? "已配置" : "缺少 Key" }}</span></div>
      <label class="config-field"><span>模型名称</span><input v-model.trim="form.model" autocomplete="off" placeholder="默认读取 .env" /></label>
      <label class="config-field"><span>API Base URL</span><input v-model.trim="form.baseUrl" type="url" autocomplete="off" placeholder="默认读取 .env" /></label>
      <label class="config-field"><span>API Key</span><input v-model.trim="form.apiKey" type="password" autocomplete="new-password" :placeholder="store.config?.llm?.key_source === 'custom' ? '留空则改用 .env' : '留空继续使用 .env'" /></label>
      <div class="safe-key"><KeyRound :size="15" /><span>{{ keyStatus() }}</span></div>
      <p v-if="formError" class="config-error" role="alert">{{ formError }}</p>
      <div class="config-actions">
        <button class="ghost-button" :disabled="store.loading" @click="restoreEnv"><RotateCcw :size="15" />恢复 .env</button>
        <button class="primary-button" :disabled="store.loading" @click="saveConfig"><Save :size="15" />{{ saved ? "已保存" : "保存配置" }}</button>
      </div>
    </section>
    <section class="status-section run-section">
      <div class="status-section-heading"><span class="status-icon yellow"><Settings2 :size="17" /></span><div><strong>本次运行</strong><small>刷新后可以 checkpoint 恢复</small></div></div>
      <dl class="status-list"><div><dt>Run ID</dt><dd>{{ store.run?.run_id?.slice(0, 10) || "尚未开始" }}</dd></div><div><dt>当前节点</dt><dd>{{ store.run?.stage || "账号设置" }}</dd></div><div><dt>数据标识</dt><dd>{{ store.run ? "真实 MCP 数据" : "等待真实连接" }}</dd></div></dl>
    </section>
    <button class="secondary-button status-refresh" @click="store.loadConfig"><RefreshCw :size="16" />重新检测</button>
  </aside>
  <button v-if="open" class="drawer-backdrop" aria-label="关闭设置" @click="emit('close')"></button>
</template>
