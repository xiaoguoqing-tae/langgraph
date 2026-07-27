<script setup>
import { computed } from "vue";
import { useRoute } from "vue-router";
import { CheckCircle2, Clock3, Database, Sparkles } from "lucide-vue-next";
import { useWorkflowStore } from "../stores/workflow";

const route = useRoute();
const store = useWorkflowStore();
const content = computed(() => ({
  setup: { eyebrow: "开始创作", title: "先让 Agent 认识你的账号", description: "账号画像只需设置一次，后续每次创作都会自动带入。" },
  trends: { eyebrow: "步骤 2 · 爆款类型", title: "选择今天要参考的爆款方向", description: "基于近期样本聚类，也可以输入自己的内容类型并用真实搜索验证。" },
  notes: { eyebrow: "步骤 3 · 参考笔记", title: "从 8 篇真实笔记里挑选结构参考", description: "建议选择 2–3 篇差异明显的内容，Agent 只学习结构与策略。" },
  compose: { eyebrow: "步骤 4 · 内容生成", title: "把爆款规律变成你的原创草稿", description: "标题、封面、正文与分镜都可以继续编辑，内容会自动保存。" },
  review: { eyebrow: "步骤 5 · 审核导出", title: "发布前做最后一轮质量检查", description: "检查原创度、事实风险和账号匹配度，再导出最终内容。" },
}[route.name] || { eyebrow: "开始创作", title: "先让 Agent 认识你的账号", description: "账号画像只需设置一次。" }));

const metrics = computed(() => {
  if (route.name === "trends") return [
    { icon: Database, label: "趋势样本", value: store.trendTypes.reduce((sum, item) => sum + item.sample_count, 0) },
    { icon: Sparkles, label: "有效类型", value: store.trendTypes.length },
    { icon: Clock3, label: "时间范围", value: `${store.profile.trend_window_days} 天` },
    { icon: CheckCircle2, label: "数据来源", value: store.isDemo ? "演示" : "MCP" },
  ];
  if (route.name === "notes") return [
    { icon: Database, label: "搜索结果", value: store.notes.length },
    { icon: Sparkles, label: "当前类型", value: store.run?.selected_type?.name || "—" },
    { icon: CheckCircle2, label: "已选参考", value: store.selectedNoteIds.length },
  ];
  if (["compose", "review"].includes(route.name)) return [
    { icon: Sparkles, label: "标题候选", value: store.draft?.title_options?.length || 0 },
    { icon: Database, label: "参考笔记", value: store.run?.selected_note_ids?.length || 0 },
    { icon: CheckCircle2, label: "原创度", value: store.review ? `${store.review.originality}%` : "待审核" },
  ];
  return [
    { icon: CheckCircle2, label: "账号画像", value: "待确认" },
    { icon: Database, label: "内容赛道", value: store.profile.niche },
    { icon: Clock3, label: "趋势周期", value: `${store.profile.trend_window_days} 天` },
  ];
});
</script>

<template>
  <header class="stage-header">
    <div class="stage-copy">
      <span class="eyebrow">{{ content.eyebrow }}</span><h1>{{ content.title }}</h1><p>{{ content.description }}</p>
      <div class="metrics-row">
        <div v-for="metric in metrics" :key="metric.label" class="metric-item"><component :is="metric.icon" :size="15" /><div><span>{{ metric.label }}</span><strong>{{ metric.value }}</strong></div></div>
      </div>
    </div>
    <img class="stage-image" src="/assets/hero-workspace.jpg" alt="笔记本上的钢笔特写" />
  </header>
</template>
