<script setup>
import { ArrowRight, Bookmark, Check, ExternalLink, Heart, MessageCircle, RefreshCw } from "lucide-vue-next";
import { computed, ref } from "vue";
import { useRouter } from "vue-router";
import { useWorkflowStore } from "../stores/workflow";
import { assetUrl } from "../utils/normalize";
const router = useRouter(); const store = useWorkflowStore(); const sort = ref("综合排序");
const canContinue = computed(() => store.selectedNoteIds.length >= 1);
function number(value) { return value >= 10000 ? `${(value / 10000).toFixed(1)}w` : value; }
async function submit() { await store.chooseNotes(); router.push("/compose"); }
</script>

<template>
  <section class="workspace-panel notes-panel">
    <div class="panel-heading note-heading"><div><h2>{{ store.run?.selected_type?.name }}</h2><p>已筛选 {{ store.notes.length }} 篇匹配内容，选择 1–4 篇作为结构参考</p></div><div class="note-tools"><select v-model="sort" aria-label="笔记排序"><option>综合排序</option><option>爆款分</option><option>收藏最多</option><option>最新发布</option></select><button class="icon-button" title="重新搜索" aria-label="重新搜索"><RefreshCw :size="17" /></button></div></div>
    <div class="note-grid">
      <article v-for="note in store.notes" :key="note.note_id" class="note-card" :class="{ selected: store.selectedNoteIds.includes(note.note_id), locked: store.selectedNoteIds.length >= 4 && !store.selectedNoteIds.includes(note.note_id) }">
        <button class="note-select" :aria-label="`选择 ${note.title}`" :disabled="store.selectedNoteIds.length >= 4 && !store.selectedNoteIds.includes(note.note_id)" @click="store.toggleNote(note.note_id)"><Check :size="15" /></button>
        <img :src="assetUrl(note.cover_url)" :alt="note.title" referrerpolicy="no-referrer" />
        <div class="note-content"><div class="note-score">爆款分 {{ note.viral_score }}</div><h3>{{ note.title }}</h3><div class="note-author"><span>{{ note.author_name }}</span><span>{{ note.published_at }}</span></div><div class="note-stats"><span><Heart :size="14" />{{ number(note.likes) }}</span><span><Bookmark :size="14" />{{ number(note.collects) }}</span><span><MessageCircle :size="14" />{{ number(note.comments) }}</span></div><p>{{ note.match_reason }}</p><a :href="note.url" target="_blank" rel="noreferrer">查看原文 <ExternalLink :size="13" /></a></div>
      </article>
    </div>
    <div class="sticky-actions selection-actions"><button class="ghost-button" @click="router.push('/trends')">重新选类型</button><div class="selection-count"><strong>已选 {{ store.selectedNoteIds.length }} / 4</strong><span>建议选择 2–3 篇差异明显的内容</span></div><button class="primary-button" :disabled="!canContinue" @click="submit">开始创作<ArrowRight :size="17" /></button></div>
  </section>
</template>
