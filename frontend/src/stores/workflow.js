import { computed, ref, watch } from "vue";
import { defineStore } from "pinia";
import { api } from "../services/api";

const defaultProfile = {
  account_name: "通勤灵感簿",
  niche: "职场穿搭",
  target_audience: "22-30 岁初入职场女性",
  persona: "理性温柔的通勤搭配博主",
  tone: "真诚、具体、有生活感",
  knowledge: "基础款穿搭、通勤场景、低成本复用",
  forbidden_claims: "不编造亲测体验，不使用绝对化功效",
  trend_window_days: 7,
};

function readStored(key, fallback) {
  try {
    const value = localStorage.getItem(key);
    return value ? JSON.parse(value) : fallback;
  } catch {
    return fallback;
  }
}

export const useWorkflowStore = defineStore("workflow", () => {
  const profile = ref(readStored("viral-studio-profile", { ...defaultProfile }));
  const run = ref(readStored("viral-studio-run", null));
  const config = ref(null);
  const loading = ref(false);
  const loadingLabel = ref("");
  const error = ref("");
  const selectedTypeId = ref("");
  const selectedNoteIds = ref([]);
  const customType = ref("");
  const typeMode = ref("recommended");
  const activeTitleIndex = ref(0);
  const activeCoverIndex = ref(0);

  const trendTypes = computed(() => run.value?.trend_types || []);
  const notes = computed(() => run.value?.candidate_notes || []);
  const draft = computed(() => run.value?.draft || null);
  const review = computed(() => run.value?.review || null);
  const isDemo = computed(() => (run.value?.data_source || config.value?.source_mode) === "demo");

  watch(profile, (value) => localStorage.setItem("viral-studio-profile", JSON.stringify(value)), { deep: true });
  watch(run, (value) => {
    if (value) localStorage.setItem("viral-studio-run", JSON.stringify(value));
    else localStorage.removeItem("viral-studio-run");
  }, { deep: true, immediate: true });

  async function withLoading(label, action) {
    loading.value = true;
    loadingLabel.value = label;
    error.value = "";
    try { return await action(); }
    catch (caught) { error.value = caught.message || "操作失败，请稍后重试"; throw caught; }
    finally { loading.value = false; loadingLabel.value = ""; }
  }

  async function loadConfig() {
    try { config.value = await api.config(); }
    catch (caught) {
      config.value = { source_mode: "offline", login: { connected: false, detail: caught.message }, llm: { mode: "unknown", model: "未连接", configured: false } };
    }
    if (run.value?.run_id) {
      try { run.value = await api.getRun(run.value.run_id); }
      catch { /* Keep the last local snapshot if the backend restarted. */ }
    }
  }

  async function start() {
    run.value = await withLoading("正在搜索近期内容并分析爆款类型", () => api.createRun(profile.value));
    selectedTypeId.value = "";
    selectedNoteIds.value = [];
    return run.value;
  }

  async function chooseType() {
    const selection = typeMode.value === "custom"
      ? { mode: "custom", custom_text: customType.value }
      : { mode: "recommended", type_id: selectedTypeId.value };
    run.value = await withLoading("正在验证类型并筛选 8 篇真实笔记", () => api.selectType(run.value.run_id, selection));
    selectedNoteIds.value = [];
    return run.value;
  }

  function toggleNote(noteId) {
    const index = selectedNoteIds.value.indexOf(noteId);
    if (index >= 0) selectedNoteIds.value.splice(index, 1);
    else if (selectedNoteIds.value.length < 4) selectedNoteIds.value.push(noteId);
  }

  async function chooseNotes() {
    run.value = await withLoading("正在拆解参考结构并生成原创内容", () => api.selectNotes(run.value.run_id, selectedNoteIds.value));
    return run.value;
  }

  function updateBody(value) { if (run.value?.draft) run.value.draft.body = value; }
  function reset() {
    run.value = null; selectedTypeId.value = ""; selectedNoteIds.value = [];
    customType.value = ""; typeMode.value = "recommended"; error.value = "";
  }

  return {
    profile, run, config, loading, loadingLabel, error, selectedTypeId, selectedNoteIds,
    customType, typeMode, activeTitleIndex, activeCoverIndex, trendTypes, notes, draft,
    review, isDemo, loadConfig, start, chooseType, toggleNote, chooseNotes, updateBody, reset,
  };
});
