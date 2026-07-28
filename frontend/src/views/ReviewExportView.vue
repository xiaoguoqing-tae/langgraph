<script setup>
import {
  AlertTriangle,
  Check,
  CheckCircle2,
  Clipboard,
  Download,
  FileDown,
  FileJson,
  Image,
  LoaderCircle,
  RotateCcw,
  Send,
  ShieldCheck,
  UserRound,
  WandSparkles,
  X,
} from "lucide-vue-next";
import { computed, nextTick, ref } from "vue";
import { useRouter } from "vue-router";
import ImageLightbox from "../components/ImageLightbox.vue";
import { useWorkflowStore } from "../stores/workflow";
import { copyText } from "../utils/clipboard";
import { assetUrl } from "../utils/normalize";

const router = useRouter();
const store = useWorkflowStore();
const copied = ref(false);
const previewOpen = ref(false);
const previewIndex = ref(0);
const publishDialogOpen = ref(false);
const publishError = ref("");
const dialogRef = ref(null);

const metrics = computed(() => [
  { label: "原创度", value: `${store.review?.originality || 0}%`, tone: "mint" },
  { label: "账号匹配", value: `${store.review?.account_match || 0}%`, tone: "purple" },
  { label: "事实风险", value: store.review?.fact_risk === "low" ? "低" : "需检查", tone: "yellow" },
  { label: "合规风险", value: store.review?.compliance_risk === "low" ? "低" : "需检查", tone: "pink" },
]);
const accountName = computed(() => store.config?.login?.account_name || store.profile.account_name || "当前登录账号");
const isPublished = computed(() => store.publishResult?.status === "published");
const titleLength = computed(() => Array.from(store.publishPayload?.title || "").length);
const canPublish = computed(() => Boolean(
  store.publishPayload?.title
  && titleLength.value <= 20
  && store.publishPayload?.content
  && store.publishPayload?.images?.length
  && !isPublished.value,
));

async function copyAll() {
  await copyText(store.publishText);
  copied.value = true;
  setTimeout(() => (copied.value = false), 1400);
}

function downloadMarkdown() {
  if (!store.publishPayload) return;
  const markdown = `# ${store.currentTitle}\n\n${store.publishPayload.content}\n\n${store.publishPayload.topics.map((tag) => `#${tag}`).join(" ")}`;
  const url = URL.createObjectURL(new Blob([markdown], { type: "text/markdown;charset=utf-8" }));
  const anchor = document.createElement("a");
  anchor.href = url;
  anchor.download = "xiaohongshu-draft.md";
  anchor.click();
  URL.revokeObjectURL(url);
}

function downloadPublishData() {
  if (!store.publishPayload) return;
  const json = JSON.stringify(store.publishPayload, null, 2);
  const url = URL.createObjectURL(new Blob([json], { type: "application/json;charset=utf-8" }));
  const anchor = document.createElement("a");
  anchor.href = url;
  anchor.download = "xiaohongshu-publish.json";
  anchor.click();
  URL.revokeObjectURL(url);
}

function openPreview(index) {
  previewIndex.value = index;
  previewOpen.value = true;
}

async function openPublishDialog() {
  publishError.value = "";
  publishDialogOpen.value = true;
  await nextTick();
  dialogRef.value?.focus();
}

function closePublishDialog() {
  if (!store.loading) publishDialogOpen.value = false;
}

async function confirmPublish() {
  publishError.value = "";
  try {
    await store.publishRun(store.publishPayload);
    publishDialogOpen.value = false;
  } catch (error) {
    publishError.value = error.message || "发布失败，请重试";
  }
}

function handleDialogKeydown(event) {
  if (event.key === "Escape") closePublishDialog();
}

function formatPublishedAt(value) {
  if (!value) return "刚刚";
  return new Intl.DateTimeFormat("zh-CN", {
    month: "2-digit",
    day: "2-digit",
    hour: "2-digit",
    minute: "2-digit",
  }).format(new Date(value));
}
</script>

<template>
  <section v-if="store.publishPayload && store.review" class="workspace-panel review-panel">
    <div class="review-hero">
      <div class="review-success"><Check :size="24" /></div>
      <div>
        <h2>{{ isPublished ? "内容已发布到小红书" : "小红书发布稿已就绪" }}</h2>
        <p>{{ isPublished ? "发布结果已记录，本篇内容不会被重复提交。" : "一篇完整成稿已通过基础审核，可核对后直接发布。" }}</p>
      </div>
      <span class="review-time">{{ isPublished ? formatPublishedAt(store.publishResult.published_at) : "刚刚完成" }}</span>
    </div>

    <div class="review-metrics">
      <div v-for="item in metrics" :key="item.label" :class="`tone-${item.tone}`">
        <span>{{ item.label }}</span><strong>{{ item.value }}</strong><CheckCircle2 :size="17" />
      </div>
    </div>

    <div class="review-columns">
      <div class="review-content">
        <div class="review-heading">
          <ShieldCheck :size="19" />
          <div><h3>发布稿预览</h3><p>最终发布内容与这里保持一致</p></div>
        </div>
        <div class="publish-preview">
          <strong>{{ store.currentTitle }}</strong>
          <div v-if="store.draft.visual_pages?.length" class="publish-image-strip">
            <button
              v-for="(page, index) in store.draft.visual_pages"
              :key="page.image_key"
              title="预览原图"
              :aria-label="`预览第 ${index + 1} 张原图`"
              @click="openPreview(index)"
            >
              <img :src="assetUrl(page.image_url)" :alt="page.source_note_title" loading="lazy" referrerpolicy="no-referrer" />
            </button>
          </div>
          <pre>{{ store.publishPayload.content }}</pre>
          <div class="tag-row editable-tags"><span v-for="tag in store.publishPayload.topics" :key="tag">#{{ tag }}</span></div>
        </div>

        <div class="review-subheading">
          <AlertTriangle :size="16" /><strong>审核建议</strong>
          <button v-if="store.review.issues.length" class="secondary-button review-optimize-all" :disabled="store.loading" @click="store.optimizeReview()">
            <WandSparkles :size="15" />优化全部
          </button>
        </div>
        <div v-for="(issue, index) in store.review.issues" :key="`${issue.title}-${index}`" class="review-issue">
          <span class="issue-icon"><AlertTriangle :size="17" /></span>
          <div><strong>{{ issue.title }}</strong><p>{{ issue.detail }}</p></div>
          <button class="secondary-button" :disabled="store.loading" @click="store.optimizeReview([index])">
            <WandSparkles :size="15" />按建议优化
          </button>
        </div>
        <div v-if="!store.review.issues.length" class="review-note">
          <CheckCircle2 :size="17" /><span>模型审核未返回需修改项，发布前仍需人工核对事实与图片版权。</span>
        </div>
      </div>

      <aside class="export-panel">
        <div class="review-heading">
          <Download :size="19" />
          <div><h3>发布准备</h3><p>核对当前登录账号后直接提交</p></div>
        </div>

        <div v-if="isPublished" class="publish-success-result">
          <span><CheckCircle2 :size="18" /></span>
          <div>
            <strong>已发布到 {{ store.publishResult.account_name }}</strong>
            <small>{{ store.publishResult.image_count }} 张图片 · {{ formatPublishedAt(store.publishResult.published_at) }}</small>
          </div>
        </div>
        <button v-else class="export-button publish-entry-button" :disabled="!canPublish" @click="openPublishDialog">
          <Send :size="18" />
          <span><strong>发布到小红书</strong><small>{{ accountName }} · {{ store.publishPayload.images.length }} 张图片</small></span>
        </button>

        <button class="export-button" @click="copyAll">
          <Clipboard :size="18" />
          <span><strong>{{ copied ? "已复制发布稿" : "复制发布稿" }}</strong><small>标题、正文、互动引导和话题</small></span>
        </button>
        <button class="export-button" @click="downloadMarkdown">
          <FileDown :size="18" /><span><strong>导出 Markdown</strong><small>适合继续整理或归档</small></span>
        </button>
        <button class="export-button" @click="downloadPublishData">
          <FileJson :size="18" /><span><strong>导出发布数据</strong><small>JSON · 含 {{ store.publishPayload.images.length }} 张原图</small></span>
        </button>
      </aside>
    </div>

    <div class="sticky-actions review-actions">
      <button class="ghost-button" @click="router.push('/compose')"><RotateCcw :size="16" />返回修改</button>
      <button class="secondary-button" @click="copyAll"><Clipboard :size="16" />{{ copied ? "已复制" : "复制发布稿" }}</button>
      <button v-if="!isPublished" class="primary-button xhs-publish-button" :disabled="!canPublish" @click="openPublishDialog">
        <Send :size="17" />发布到小红书
      </button>
      <span v-else class="published-action"><CheckCircle2 :size="17" />已发布</span>
    </div>
  </section>

  <Teleport to="body">
    <div v-if="publishDialogOpen" class="publish-dialog-backdrop" @click.self="closePublishDialog">
      <section
        ref="dialogRef"
        class="publish-dialog"
        role="dialog"
        aria-modal="true"
        aria-labelledby="publish-dialog-title"
        tabindex="-1"
        @keydown="handleDialogKeydown"
      >
        <header class="publish-dialog-header">
          <div>
            <span class="publish-dialog-icon"><Send :size="19" /></span>
            <div><h2 id="publish-dialog-title">确认发布到小红书</h2><p>发布后内容将立即出现在当前账号</p></div>
          </div>
          <button class="publish-dialog-close" title="关闭" aria-label="关闭发布确认" :disabled="store.loading" @click="closePublishDialog"><X :size="19" /></button>
        </header>

        <div class="publish-confirm-summary">
          <div><UserRound :size="16" /><span>发布账号</span><strong>{{ accountName }}</strong></div>
          <div><Image :size="16" /><span>图片数量</span><strong>{{ store.publishPayload.images.length }} 张</strong></div>
        </div>

        <div class="publish-confirm-content">
          <div class="publish-confirm-field">
            <span>标题 <small :class="{ danger: titleLength > 20 }">{{ titleLength }} / 20</small></span>
            <strong>{{ store.publishPayload.title }}</strong>
          </div>
          <div class="publish-confirm-field">
            <span>正文 <small>{{ store.publishPayload.content.length }} 字</small></span>
            <pre>{{ store.publishPayload.content }}</pre>
          </div>
          <div class="publish-confirm-images">
            <button
              v-for="(page, index) in store.draft.visual_pages"
              :key="`confirm-${page.image_key}`"
              :aria-label="`预览第 ${index + 1} 张发布图片`"
              @click="openPreview(index)"
            >
              <img :src="assetUrl(page.image_url)" :alt="page.source_note_title" referrerpolicy="no-referrer" />
              <span>{{ index + 1 }}</span>
            </button>
          </div>
        </div>

        <p v-if="publishError" class="publish-dialog-error" role="alert"><AlertTriangle :size="16" />{{ publishError }}</p>
        <footer class="publish-dialog-actions">
          <button class="ghost-button" :disabled="store.loading" @click="closePublishDialog">取消</button>
          <button class="primary-button xhs-publish-button" :disabled="store.loading || !canPublish" @click="confirmPublish">
            <LoaderCircle v-if="store.loading" class="spin-icon" :size="17" />
            <Send v-else :size="17" />
            {{ store.loading ? "正在发布" : publishError ? "重试发布" : "确认发布" }}
          </button>
        </footer>
      </section>
    </div>
  </Teleport>

  <ImageLightbox v-model="previewOpen" :images="store.draft?.visual_pages || []" :initial-index="previewIndex" />
</template>
