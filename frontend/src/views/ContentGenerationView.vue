<script setup>
import { CheckCircle2, Copy, ExternalLink, FileText, Image, Maximize2, Save, Sparkles } from "lucide-vue-next";
import { ref } from "vue";
import { useRouter } from "vue-router";
import ImageLightbox from "../components/ImageLightbox.vue";
import { useWorkflowStore } from "../stores/workflow";
import { copyText } from "../utils/clipboard";
import { assetUrl } from "../utils/normalize";
const router = useRouter(); const store = useWorkflowStore(); const copied = ref(false);
const previewOpen = ref(false); const previewIndex = ref(0);
async function copyPost() { await copyText(store.publishText); copied.value = true; setTimeout(() => (copied.value = false), 1400); }
function openPreview(index) { previewIndex.value = index; previewOpen.value = true; }
</script>

<template>
  <section v-if="store.draft" class="compose-layout">
    <div class="workspace-panel editor-panel">
      <div class="panel-heading"><div class="heading-icon pink"><FileText :size="19" /></div><div><h2>小红书图文发布稿</h2><p>已按勾选笔记生成新的正文和图文编排</p></div><span class="autosave"><Save :size="14" />已自动保存</span></div>
      <div class="publish-ready-bar"><CheckCircle2 :size="17" /><div><strong>图文发布字段已齐全</strong><span>标题、正文、话题、原图、叠字和图片顺序</span></div></div>
      <div class="editor-section"><div class="editor-label"><span>标题候选</span><small>当前选择会同步到发布稿</small></div><div class="title-options"><button v-for="(title, index) in store.draft.title_options" :key="title" :class="{ selected: store.activeTitleIndex === index }" @click="store.activeTitleIndex = index"><span>{{ index + 1 }}</span>{{ title }}<CheckCircle2 :size="16" /></button></div></div>
      <div class="editor-section cover-section"><div class="editor-label"><span>封面文案</span></div><div class="cover-options"><button v-for="(cover, index) in store.draft.cover_options" :key="cover" :class="{ selected: store.activeCoverIndex === index }" @click="store.activeCoverIndex = index"><Image :size="15" />{{ cover }}</button></div></div>
      <div class="editor-section body-section"><div class="editor-label"><span>正文</span><small>{{ store.draft.body.length }} 字</small></div><textarea :value="store.draft.body" @input="store.updateBody($event.target.value)"></textarea></div>
      <div v-if="store.draft.visual_pages?.length" class="editor-section visual-section">
        <div class="editor-label"><span>原图图文编排</span><small>{{ store.draft.visual_pages.length }} 张 · 来自勾选笔记</small></div>
        <div class="visual-pages-grid">
          <figure v-for="(page, index) in store.draft.visual_pages" :key="page.image_key" class="visual-page">
            <button class="visual-page-media" title="预览原图" :aria-label="`预览第 ${index + 1} 张原图`" @click="openPreview(index)">
              <img :src="assetUrl(page.image_url)" :alt="`${page.source_note_title} 第 ${page.source_image_index + 1} 张图`" loading="lazy" referrerpolicy="no-referrer" />
              <span class="visual-page-number">{{ index + 1 }}</span>
              <span class="visual-preview-icon"><Maximize2 :size="15" /></span>
              <strong v-if="page.overlay_text" class="visual-page-overlay">{{ page.overlay_text }}</strong>
            </button>
            <figcaption>
              <div><strong>{{ page.role || `第 ${index + 1} 页` }}</strong><span>原图 {{ page.source_image_index + 1 }}</span></div>
              <p v-if="page.caption">{{ page.caption }}</p>
              <a :href="page.source_url" target="_blank" rel="noreferrer">{{ page.source_note_title }}<ExternalLink :size="12" /></a>
            </figcaption>
          </figure>
        </div>
      </div>
      <div class="editor-section"><div class="editor-label"><span>标签</span></div><div class="tag-row editable-tags"><span v-for="tag in store.draft.tags" :key="tag">#{{ tag }}</span></div></div>
      <div class="sticky-actions editor-actions"><button class="secondary-button" @click="copyPost"><Copy :size="16" />{{ copied ? "已复制发布稿" : "复制发布稿" }}</button><button class="primary-button" @click="router.push('/review')">进入审核<CheckCircle2 :size="17" /></button></div>
    </div>
    <aside class="workspace-panel strategy-panel">
      <div class="panel-heading compact-heading"><div class="heading-icon mint"><Sparkles :size="18" /></div><div><h2>仿写策略</h2><p>来自勾选笔记的钩子、节奏和结构</p></div></div>
      <div class="strategy-list"><div v-for="(item, index) in store.draft.strategies" :key="item"><span>{{ index + 1 }}</span><p>{{ item }}</p></div></div>
      <div class="strategy-block"><span>图片分镜</span><ol><li v-for="item in store.draft.storyboard" :key="item">{{ item }}</li></ol></div>
      <div class="strategy-block"><span>评论引导</span><p>{{ store.draft.cta }}</p></div>
      <div class="reference-thumbs"><img v-for="note in store.notes.filter(item => store.run.selected_note_ids.includes(item.note_id))" :key="note.note_id" :src="assetUrl(note.cover_url)" :alt="note.title" referrerpolicy="no-referrer" /></div>
    </aside>
  </section>
  <ImageLightbox v-model="previewOpen" :images="store.draft?.visual_pages || []" :initial-index="previewIndex" />
</template>
