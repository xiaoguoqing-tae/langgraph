<script setup>
import { AlertTriangle, Check, CheckCircle2, Clipboard, Download, FileDown, RotateCcw, ShieldCheck } from "lucide-vue-next";
import { computed, ref } from "vue";
import { useRouter } from "vue-router";
import { useWorkflowStore } from "../stores/workflow";
const router = useRouter(); const store = useWorkflowStore(); const copied = ref(false);
const metrics = computed(() => [
  { label: "原创度", value: `${store.review?.originality || 0}%`, tone: "mint" },
  { label: "账号匹配", value: `${store.review?.account_match || 0}%`, tone: "purple" },
  { label: "事实风险", value: store.review?.fact_risk === "low" ? "低" : "需检查", tone: "yellow" },
  { label: "合规风险", value: store.review?.compliance_risk === "low" ? "低" : "需检查", tone: "pink" },
]);
async function copyAll() {
  const title = store.draft.title_options[store.activeTitleIndex];
  await navigator.clipboard.writeText(`${title}\n\n${store.draft.body}\n\n${store.draft.tags.map((tag) => `#${tag}`).join(" ")}`);
  copied.value = true; setTimeout(() => (copied.value = false), 1400);
}
function downloadMarkdown() {
  const title = store.draft.title_options[store.activeTitleIndex];
  const markdown = `# ${title}\n\n${store.draft.body}\n\n${store.draft.tags.map((tag) => `#${tag}`).join(" ")}`;
  const url = URL.createObjectURL(new Blob([markdown], { type: "text/markdown;charset=utf-8" }));
  const anchor = document.createElement("a"); anchor.href = url; anchor.download = "xiaohongshu-draft.md"; anchor.click(); URL.revokeObjectURL(url);
}
</script>

<template>
  <section class="workspace-panel review-panel">
    <div class="review-hero"><div class="review-success"><Check :size="24" /></div><div><h2>草稿已通过基础审核</h2><p>没有发现明显的复制、事实或平台合规风险。</p></div><span class="review-time">刚刚完成</span></div>
    <div class="review-metrics"><div v-for="item in metrics" :key="item.label" :class="`tone-${item.tone}`"><span>{{ item.label }}</span><strong>{{ item.value }}</strong><CheckCircle2 :size="17" /></div></div>
    <div class="review-columns">
      <div class="review-content"><div class="review-heading"><ShieldCheck :size="19" /><div><h3>审核结果</h3><p>按风险等级从高到低排列</p></div></div><div v-for="issue in store.review?.issues" :key="issue.title" class="review-issue"><span class="issue-icon"><AlertTriangle :size="17" /></span><div><strong>{{ issue.title }}</strong><p>{{ issue.detail }}</p></div><button class="secondary-button">标记已处理</button></div><div class="review-note"><CheckCircle2 :size="17" /><span>连续重复短语检查通过 · 标题与正文一致 · 未发现绝对化功效描述</span></div></div>
      <aside class="export-panel"><div class="review-heading"><Download :size="19" /><div><h3>导出内容</h3><p>第一版暂不自动发布</p></div></div><button class="export-button" @click="copyAll"><Clipboard :size="18" /><span><strong>{{ copied ? "已复制全文" : "复制全文" }}</strong><small>标题、正文和标签</small></span></button><button class="export-button" @click="downloadMarkdown"><FileDown :size="18" /><span><strong>导出 Markdown</strong><small>适合继续整理或归档</small></span></button><button class="export-button"><Download :size="18" /><span><strong>导出图片分镜</strong><small>{{ store.draft?.storyboard?.length || 0 }} 个画面建议</small></span></button></aside>
    </div>
    <div class="sticky-actions review-actions"><button class="ghost-button" @click="router.push('/compose')"><RotateCcw :size="16" />返回修改</button><button class="primary-button" @click="copyAll"><Clipboard :size="17" />{{ copied ? "已复制" : "复制并完成" }}</button></div>
  </section>
</template>
