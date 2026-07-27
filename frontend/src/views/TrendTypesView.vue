<script setup>
import { ArrowRight, Check, ChevronDown, Flame, Search, Sparkles, TrendingUp } from "lucide-vue-next";
import { computed } from "vue";
import { useRouter } from "vue-router";
import { useWorkflowStore } from "../stores/workflow";
const router = useRouter(); const store = useWorkflowStore();
const canContinue = computed(() => store.typeMode === "custom" ? store.customType.trim().length >= 4 : Boolean(store.selectedTypeId));
async function submit() { await store.chooseType(); router.push("/notes"); }
</script>

<template>
  <section class="workspace-panel trends-panel">
    <div class="panel-heading"><div class="heading-icon yellow"><Flame :size="19" /></div><div><h2>近期爆款类型</h2><p>按趋势强度、样本量和内容差异综合排序</p></div><button class="secondary-button"><Search :size="16" />重新分析</button></div>
    <div class="type-mode-row"><div class="segmented-control"><button :class="{ active: store.typeMode === 'recommended' }" @click="store.typeMode = 'recommended'">系统推荐</button><button :class="{ active: store.typeMode === 'custom' }" @click="store.typeMode = 'custom'">自定义类型</button></div><span v-if="store.typeMode === 'custom'" class="verification-note"><Sparkles :size="15" />将通过真实笔记验证，不预设趋势分</span></div>
    <div v-if="store.typeMode === 'recommended'" class="type-grid">
      <button v-for="item in store.trendTypes" :key="item.type_id" class="trend-card" :class="{ selected: store.selectedTypeId === item.type_id }" @click="store.selectedTypeId = item.type_id">
        <span class="check-badge"><Check :size="14" /></span>
        <div class="trend-card-top"><span class="trend-score"><Flame :size="14" />{{ item.trend_score }}</span><span class="growth"><TrendingUp :size="14" />{{ item.growth == null ? `近 ${store.profile.trend_window_days} 天实时样本` : `+${item.growth}%` }}</span></div>
        <h3>{{ item.name }}</h3><p>{{ item.description }}</p>
        <div class="tag-row"><span v-for="tag in item.keywords" :key="tag">{{ tag }}</span></div>
        <div class="trend-card-footer"><span>{{ item.sample_count }} 篇样本</span><span>查看结构 <ChevronDown :size="13" /></span></div>
      </button>
    </div>
    <div v-else class="custom-type-box">
      <div class="custom-icon"><Sparkles :size="24" /></div><div class="custom-copy"><h3>描述你想找的内容类型</h3><p>可以包含目标人群、场景、内容形式或标题风格。</p></div>
      <textarea v-model="store.customType" maxlength="240" rows="5" placeholder="例如：适合打工人的低成本周末疗愈计划，真实记录风格，强调可复制步骤"></textarea>
      <div class="custom-meta"><span>Agent 会扩展搜索词，并用真实结果验证</span><span>{{ store.customType.length }} / 240</span></div>
    </div>
    <div class="sticky-actions"><button class="ghost-button" @click="router.push('/setup')">返回账号设置</button><div class="action-hint">{{ store.typeMode === 'custom' ? '输入至少 4 个字' : store.selectedTypeId ? '已选择 1 个类型' : '请选择一个类型' }}</div><button class="primary-button" :disabled="!canContinue" @click="submit">{{ store.typeMode === 'custom' ? '搜索这个类型' : '使用这个类型' }}<ArrowRight :size="17" /></button></div>
  </section>
</template>
