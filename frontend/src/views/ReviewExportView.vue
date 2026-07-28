<script setup>
import { AlertTriangle, Check, CheckCircle2, Clipboard, Download, FileDown, FileJson, RotateCcw, ShieldCheck, WandSparkles } from "lucide-vue-next";
import { computed, ref } from "vue";
import { useRouter } from "vue-router";
import ImageLightbox from "../components/ImageLightbox.vue";
import { useWorkflowStore } from "../stores/workflow";
import { copyText } from "../utils/clipboard";
import { assetUrl } from "../utils/normalize";
const router = useRouter(); const store = useWorkflowStore(); const copied = ref(false);
const previewOpen = ref(false); const previewIndex = ref(0);
const metrics = computed(() => [
  { label: "原创度", value: `${store.review?.originality || 0}%`, tone: "mint" },
  { label: "账号匹配", value: `${store.review?.account_match || 0}%`, tone: "purple" },
  { label: "事实风险", value: store.review?.fact_risk === "low" ? "低" : "需检查", tone: "yellow" },
  { label: "合规风险", value: store.review?.compliance_risk === "low" ? "低" : "需检查", tone: "pink" },
]);
async function copyAll() {
  await copyText(store.publishText);
  copied.value = true; setTimeout(() => (copied.value = false), 1400);
}
function downloadMarkdown() {
  if (!store.publishPayload) return;
  const markdown = `# ${store.currentTitle}\n\n${store.publishPayload.content}\n\n${store.publishPayload.topics.map((tag) => `#${tag}`).join(" ")}`;
  const url = URL.createObjectURL(new Blob([markdown], { type: "text/markdown;charset=utf-8" }));
  const anchor = document.createElement("a"); anchor.href = url; anchor.download = "xiaohongshu-draft.md"; anchor.click(); URL.revokeObjectURL(url);
}
function downloadPublishData() {
  if (!store.publishPayload) return;
  const json = JSON.stringify(store.publishPayload, null, 2);
  const url = URL.createObjectURL(new Blob([json], { type: "application/json;charset=utf-8" }));
  const anchor = document.createElement("a"); anchor.href = url; anchor.download = "xiaohongshu-publish.json"; anchor.click(); URL.revokeObjectURL(url);
}
function openPreview(index) { previewIndex.value = index; previewOpen.value = true; }
</script>

<template>
  <section v-if="store.publishPayload && store.review" class="workspace-panel review-panel">
    <div class="review-hero"><div class="review-success"><Check :size="24" /></div><div><h2>小红书发布稿已就绪</h2><p>一篇完整成稿已通过基础审核，可直接复制到发布页面。</p></div><span class="review-time">刚刚完成</span></div>
    <div class="review-metrics"><div v-for="item in metrics" :key="item.label" :class="`tone-${item.tone}`"><span>{{ item.label }}</span><strong>{{ item.value }}</strong><CheckCircle2 :size="17" /></div></div>
    <div class="review-columns">
      <div class="review-content"><div class="review-heading"><ShieldCheck :size="19" /><div><h3>发布稿预览</h3><p>最终复制内容与这里保持一致</p></div></div><div class="publish-preview"><strong>{{ store.currentTitle }}</strong><div v-if="store.draft.visual_pages?.length" class="publish-image-strip"><button v-for="(page, index) in store.draft.visual_pages" :key="page.image_key" title="预览原图" :aria-label="`预览第 ${index + 1} 张原图`" @click="openPreview(index)"><img :src="assetUrl(page.image_url)" :alt="page.source_note_title" loading="lazy" referrerpolicy="no-referrer" /></button></div><pre>{{ store.publishPayload.content }}</pre><div class="tag-row editable-tags"><span v-for="tag in store.publishPayload.topics" :key="tag">#{{ tag }}</span></div></div><div class="review-subheading"><AlertTriangle :size="16" /><strong>审核建议</strong><button v-if="store.review.issues.length" class="secondary-button review-optimize-all" :disabled="store.loading" @click="store.optimizeReview()"><WandSparkles :size="15" />优化全部</button></div><div v-for="(issue, index) in store.review.issues" :key="`${issue.title}-${index}`" class="review-issue"><span class="issue-icon"><AlertTriangle :size="17" /></span><div><strong>{{ issue.title }}</strong><p>{{ issue.detail }}</p></div><button class="secondary-button" :disabled="store.loading" @click="store.optimizeReview([index])"><WandSparkles :size="15" />按建议优化</button></div><div v-if="!store.review.issues.length" class="review-note"><CheckCircle2 :size="17" /><span>模型审核未返回需修改项，发布前仍需人工核对事实与图片版权。</span></div></div>
      <aside class="export-panel"><div class="review-heading"><Download :size="19" /><div><h3>发布准备</h3><p>发布接口接入后可直接提交结构化数据</p></div></div><button class="export-button" @click="copyAll"><Clipboard :size="18" /><span><strong>{{ copied ? "已复制发布稿" : "复制发布稿" }}</strong><small>标题、正文、互动引导和话题</small></span></button><button class="export-button" @click="downloadMarkdown"><FileDown :size="18" /><span><strong>导出 Markdown</strong><small>适合继续整理或归档</small></span></button><button class="export-button" @click="downloadPublishData"><FileJson :size="18" /><span><strong>导出发布数据</strong><small>JSON · 含封面和 {{ store.draft?.storyboard?.length || 0 }} 个分镜</small></span></button></aside>
    </div>
    <div class="sticky-actions review-actions"><button class="ghost-button" @click="router.push('/compose')"><RotateCcw :size="16" />返回修改</button><button class="primary-button" @click="copyAll"><Clipboard :size="17" />{{ copied ? "已复制发布稿" : "复制发布稿" }}</button></div>
  </section>
  <ImageLightbox v-model="previewOpen" :images="store.draft?.visual_pages || []" :initial-index="previewIndex" />
</template>
