<script setup>
import { Cloud, Database, KeyRound, QrCode, RefreshCw, Settings2, X } from "lucide-vue-next";
import { useWorkflowStore } from "../stores/workflow";
defineProps({ open: Boolean }); const emit = defineEmits(["close"]); const store = useWorkflowStore();
</script>

<template>
  <aside class="status-panel" :class="{ open }">
    <div class="status-title"><div><span>运行配置</span><small>连接状态与本次任务</small></div><button class="icon-button close-settings" title="关闭设置" aria-label="关闭设置" @click="emit('close')"><X :size="18" /></button></div>
    <section class="status-section">
      <div class="status-section-heading"><span class="status-icon mint"><Database :size="17" /></span><div><strong>小红书数据</strong><small>只读搜索与详情工具</small></div><span class="status-badge" :class="store.config?.login?.connected ? 'success' : 'danger'">{{ store.config?.login?.connected ? "已连接" : "未连接" }}</span></div>
      <div class="real-mode-row"><strong>真实 MCP</strong><span>未启用演示回退</span></div>
      <dl class="status-list"><div><dt>当前模式</dt><dd>{{ store.config?.source_mode || "检测中" }}</dd></div><div><dt>MCP 地址</dt><dd>{{ store.config?.mcp_url || "—" }}</dd></div></dl>
      <button v-if="store.config && !store.config.login?.connected" class="secondary-button login-button" @click="store.loadLoginQr"><QrCode :size="16" />获取登录二维码</button>
      <div v-if="store.loginQr?.img" class="login-qr"><img :src="store.loginQr.img" alt="小红书登录二维码" /><span>使用小红书 App 扫码后点击重新检测</span></div>
    </section>
    <section class="status-section">
      <div class="status-section-heading"><span class="status-icon pink"><Cloud :size="17" /></span><div><strong>内容模型</strong><small>生成标题、正文和审核</small></div><span class="status-badge" :class="store.config?.llm?.configured ? 'success' : 'danger'">{{ store.config?.llm?.configured ? "已配置" : "缺少 Key" }}</span></div>
      <label class="config-field"><span>模型名称</span><input :value="store.config?.llm?.model || '检测中'" readonly /></label>
      <label class="config-field"><span>运行方式</span><input :value="store.config?.llm?.mode || '—'" readonly /></label>
      <label class="config-field"><span>API Base URL</span><input :value="store.config?.llm?.base_url || '—'" readonly /></label>
      <div class="safe-key"><KeyRound :size="15" /><span>API Key 仅从后端环境读取</span></div>
    </section>
    <section class="status-section run-section">
      <div class="status-section-heading"><span class="status-icon yellow"><Settings2 :size="17" /></span><div><strong>本次运行</strong><small>刷新后可从 checkpoint 恢复</small></div></div>
      <dl class="status-list"><div><dt>Run ID</dt><dd>{{ store.run?.run_id?.slice(0, 10) || "尚未开始" }}</dd></div><div><dt>当前节点</dt><dd>{{ store.run?.stage || "账号设置" }}</dd></div><div><dt>数据标识</dt><dd>{{ store.run ? "真实 MCP 数据" : "等待真实连接" }}</dd></div></dl>
    </section>
    <button class="secondary-button status-refresh" @click="store.loadConfig"><RefreshCw :size="16" />重新检测</button>
  </aside>
  <button v-if="open" class="drawer-backdrop" aria-label="关闭设置" @click="emit('close')"></button>
</template>
