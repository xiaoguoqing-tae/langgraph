<script setup>
import { ArrowRight, CheckCircle2, ShieldCheck, Sparkles } from "lucide-vue-next";
import { useRouter } from "vue-router";
import { useWorkflowStore } from "../stores/workflow";
const router = useRouter(); const store = useWorkflowStore();
async function start() { await store.start(); router.push("/trends"); }
</script>

<template>
  <section class="workspace-panel setup-panel">
    <div class="panel-heading"><div class="heading-icon mint"><Sparkles :size="19" /></div><div><h2>账号画像与创作约束</h2><p>让每次生成都保持同一人设和内容边界</p></div><span class="autosave"><CheckCircle2 :size="14" />本地自动保存</span></div>
    <div class="form-grid">
      <label class="form-field"><span>账号名称</span><input v-model="store.profile.account_name" maxlength="40" autocomplete="off" /></label>
      <label class="form-field"><span>内容赛道</span><input v-model="store.profile.niche" maxlength="40" autocomplete="off" /></label>
      <label class="form-field wide"><span>目标人群</span><input v-model="store.profile.target_audience" maxlength="120" /></label>
      <label class="form-field wide"><span>账号人设</span><textarea v-model="store.profile.persona" rows="3" maxlength="120"></textarea><small>{{ store.profile.persona.length }} / 120</small></label>
      <label class="form-field"><span>表达语气</span><textarea v-model="store.profile.tone" rows="3" maxlength="120"></textarea></label>
      <label class="form-field"><span>知识与素材</span><textarea v-model="store.profile.knowledge" rows="3" maxlength="1000"></textarea></label>
      <label class="form-field wide"><span>禁止表达</span><input v-model="store.profile.forbidden_claims" maxlength="500" /></label>
    </div>
    <div class="setup-footer">
      <div class="period-setting"><span>趋势范围</span><div class="segmented-control"><button v-for="days in [7, 14, 30]" :key="days" :class="{ active: store.profile.trend_window_days === days }" @click="store.profile.trend_window_days = days">{{ days }} 天</button></div></div>
      <div class="privacy-note"><ShieldCheck :size="17" /><span>登录凭证和 API Key 不会发送给大模型</span></div>
      <button class="primary-button" :disabled="store.profile.niche.trim().length < 2 || store.profile.account_name.trim().length < 2 || !store.isReady" @click="start">{{ store.isReady ? "开始分析" : "等待真实服务" }}<ArrowRight :size="17" /></button>
    </div>
  </section>
</template>
