<script setup>
import { Check, FileCheck2, FilePenLine, Flame, Layers3, Settings2, UserRound, X } from "lucide-vue-next";
import { computed } from "vue";
import { useRoute, useRouter } from "vue-router";
import { useWorkflowStore } from "../stores/workflow";

defineProps({ mobileOpen: Boolean });
const emit = defineEmits(["open-settings", "close"]);
const route = useRoute(); const router = useRouter(); const store = useWorkflowStore();
const steps = [
  { number: 1, label: "账号设置", caption: "人设与约束", route: "setup", icon: Settings2 },
  { number: 2, label: "爆款类型", caption: "推荐或自定义", route: "trends", icon: Flame },
  { number: 3, label: "参考笔记", caption: "最多选择 4 篇", route: "notes", icon: Layers3 },
  { number: 4, label: "内容生成", caption: "标题到正文", route: "compose", icon: FilePenLine },
  { number: 5, label: "审核导出", caption: "原创与合规", route: "review", icon: FileCheck2 },
];
const current = computed(() => Number(route.meta.step || 1));
function canVisit(step) {
  if (step.number === 1) return true;
  if (step.number === 2) return Boolean(store.run?.trend_types?.length);
  if (step.number === 3) return Boolean(store.run?.candidate_notes?.length);
  return Boolean(store.draft);
}
</script>

<template>
  <aside class="sidebar" :class="{ 'mobile-open': mobileOpen }">
    <button class="icon-button mobile-sidebar-close" title="关闭创作流程" aria-label="关闭创作流程" @click="emit('close')"><X :size="18" /></button>
    <div class="brand-block"><div class="brand-mark"><Flame :size="20" /></div><div><strong>爆款工坊</strong><span>Viral Note Studio</span></div></div>
    <div class="account-card"><span class="account-avatar" aria-hidden="true"><UserRound :size="20" /></span><div class="account-copy"><strong>{{ store.profile.account_name || "未设置账号" }}</strong><span>{{ store.profile.niche || "等待填写内容赛道" }}</span></div><span class="online-dot" :class="{ offline: !store.config?.login?.connected }" :title="store.config?.login?.connected ? '小红书已连接' : '小红书未连接'"></span></div>
    <div class="progress-heading"><span>创作流程</span><strong>{{ Math.round(((current - 1) / 4) * 100) }}%</strong></div>
    <div class="progress-track"><span :style="{ width: `${Math.max(6, ((current - 1) / 4) * 100)}%` }"></span></div>
    <nav class="workflow-nav" aria-label="创作流程">
      <button v-for="step in steps" :key="step.route" class="step-button" :class="{ active: current === step.number, complete: current > step.number }" :disabled="!canVisit(step)" @click="router.push({ name: step.route }); emit('close')">
        <span class="step-icon"><Check v-if="current > step.number" :size="16" /><component :is="step.icon" v-else :size="16" /></span>
        <span class="step-copy"><strong>{{ step.label }}</strong><small>{{ step.caption }}</small></span>
      </button>
    </nav>
    <div class="drafts-block">
      <div class="section-label"><span>最近草稿</span><button @click="store.reset(); router.push('/setup')">新建</button></div>
      <button v-if="store.draft" class="draft-item active" @click="router.push('/compose')"><FilePenLine :size="15" /><span><strong>{{ store.currentTitle || "未命名草稿" }}</strong><small>本次真实运行</small></span></button>
      <p v-else class="draft-empty">暂无真实草稿</p>
    </div>
    <button class="mobile-settings" @click="emit('open-settings')"><Settings2 :size="18" />模型与连接</button>
  </aside>
</template>
