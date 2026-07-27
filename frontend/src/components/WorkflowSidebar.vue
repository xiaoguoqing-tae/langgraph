<script setup>
import { Check, FileCheck2, FilePenLine, Flame, Layers3, Settings2, X } from "lucide-vue-next";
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
    <div class="account-card"><img src="/assets/avatar.jpg" alt="通勤灵感簿账号头像" /><div class="account-copy"><strong>{{ store.profile.account_name }}</strong><span>{{ store.profile.niche }}</span></div><span class="online-dot" title="小红书已连接"></span></div>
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
      <button class="draft-item active"><FilePenLine :size="15" /><span><strong>通勤公式整理</strong><small>刚刚自动保存</small></span></button>
      <button class="draft-item"><FilePenLine :size="15" /><span><strong>一衣多穿实验</strong><small>昨天 18:42</small></span></button>
    </div>
    <button class="mobile-settings" @click="emit('open-settings')"><Settings2 :size="18" />模型与连接</button>
  </aside>
</template>
