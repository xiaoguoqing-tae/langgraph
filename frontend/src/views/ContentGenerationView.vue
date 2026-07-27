<script setup>
import { CheckCircle2, Copy, FileText, Image, Save, Sparkles } from "lucide-vue-next";
import { ref } from "vue";
import { useRouter } from "vue-router";
import { useWorkflowStore } from "../stores/workflow";
const router = useRouter(); const store = useWorkflowStore(); const copied = ref(false);
async function copyBody() { await navigator.clipboard.writeText(store.draft.body); copied.value = true; setTimeout(() => (copied.value = false), 1400); }
</script>

<template>
  <section v-if="store.draft" class="compose-layout">
    <div class="workspace-panel editor-panel">
      <div class="panel-heading"><div class="heading-icon pink"><FileText :size="19" /></div><div><h2>内容草稿</h2><p>参考结构，不复制原文</p></div><span class="autosave"><Save :size="14" />已自动保存</span></div>
      <div class="editor-section"><div class="editor-label"><span>标题候选</span><small>选择一个作为最终标题</small></div><div class="title-options"><button v-for="(title, index) in store.draft.title_options" :key="title" :class="{ selected: store.activeTitleIndex === index }" @click="store.activeTitleIndex = index"><span>{{ index + 1 }}</span>{{ title }}<CheckCircle2 :size="16" /></button></div></div>
      <div class="editor-section cover-section"><div class="editor-label"><span>封面文案</span></div><div class="cover-options"><button v-for="(cover, index) in store.draft.cover_options" :key="cover" :class="{ selected: store.activeCoverIndex === index }" @click="store.activeCoverIndex = index"><Image :size="15" />{{ cover }}</button></div></div>
      <div class="editor-section body-section"><div class="editor-label"><span>正文</span><small>{{ store.draft.body.length }} 字</small></div><textarea :value="store.draft.body" @input="store.updateBody($event.target.value)"></textarea></div>
      <div class="editor-section"><div class="editor-label"><span>标签</span></div><div class="tag-row editable-tags"><span v-for="tag in store.draft.tags" :key="tag">#{{ tag }}</span></div></div>
      <div class="sticky-actions editor-actions"><button class="secondary-button" @click="copyBody"><Copy :size="16" />{{ copied ? "已复制" : "复制正文" }}</button><button class="primary-button" @click="router.push('/review')">进入审核<CheckCircle2 :size="17" /></button></div>
    </div>
    <aside class="workspace-panel strategy-panel">
      <div class="panel-heading compact-heading"><div class="heading-icon mint"><Sparkles :size="18" /></div><div><h2>创作策略</h2><p>从参考笔记提取的抽象规律</p></div></div>
      <div class="strategy-list"><div v-for="(item, index) in store.draft.strategies" :key="item"><span>{{ index + 1 }}</span><p>{{ item }}</p></div></div>
      <div class="strategy-block"><span>图片分镜</span><ol><li v-for="item in store.draft.storyboard" :key="item">{{ item }}</li></ol></div>
      <div class="strategy-block"><span>评论引导</span><p>{{ store.draft.cta }}</p></div>
      <div class="reference-thumbs"><img v-for="note in store.notes.filter(item => store.run.selected_note_ids.includes(item.note_id))" :key="note.note_id" :src="note.cover_url" :alt="note.title" /></div>
    </aside>
  </section>
</template>
