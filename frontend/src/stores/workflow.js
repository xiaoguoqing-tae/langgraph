import { computed, ref, watch } from "vue";
import { defineStore } from "pinia";
import { api } from "../services/api";
import { normalizeRun } from "../utils/normalize";

const defaultProfile = {
  account_name: "",
  niche: "",
  target_audience: "",
  persona: "",
  tone: "",
  knowledge: "",
  forbidden_claims: "",
  trend_window_days: 7,
};

const PROFILE_STORAGE_KEY = "viral-studio-profile-v2";

function readStored(key, fallback) {
  try {
    const value = localStorage.getItem(key);
    return value ? JSON.parse(value) : fallback;
  } catch {
    return fallback;
  }
}

export const useWorkflowStore = defineStore("workflow", () => {
  const profile = ref(readStored(PROFILE_STORAGE_KEY, { ...defaultProfile }));
  const run = ref(normalizeRun(readStored("viral-studio-run", null)));
  const config = ref(null);
  const loginQr = ref(null);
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
  const publishResult = computed(() => run.value?.publish_result || null);
  const isReady = computed(() => Boolean(config.value?.ready));
  const readinessIssues = computed(() => config.value?.issues || []);
  const currentTitle = computed(() => draft.value?.title_options?.[activeTitleIndex.value] || draft.value?.selected_title || "");
  const currentCover = computed(() => draft.value?.cover_options?.[activeCoverIndex.value] || draft.value?.selected_cover || "");
  const publishPayload = computed(() => {
    if (!draft.value) return null;
    const content = [draft.value.body, draft.value.cta].filter(Boolean).join("\n\n");
    return {
      ...(draft.value.publish_payload || {}),
      platform: "xiaohongshu",
      content_type: "image_text",
      title: currentTitle.value,
      content,
      topics: draft.value.tags || [],
      cover_text: currentCover.value,
      image_plan: draft.value.storyboard || [],
      images: draft.value.visual_pages?.map((page) => page.image_url) || [],
      image_pages: draft.value.visual_pages || [],
      image_source: "selected_reference_notes",
      status: "ready_for_review",
    };
  });
  const publishText = computed(() => {
    if (!publishPayload.value) return "";
    const topicLine = publishPayload.value.topics.map((tag) => `#${tag}`).join(" ");
    return [publishPayload.value.title, publishPayload.value.content, topicLine].filter(Boolean).join("\n\n");
  });

  watch(profile, (value) => localStorage.setItem(PROFILE_STORAGE_KEY, JSON.stringify(value)), { deep: true });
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
      config.value = { ready: false, issues: [caught.message], source_mode: "offline", login: { connected: false, detail: caught.message }, llm: { mode: "api", model: "未连接", configured: false } };
    }
    if (run.value?.run_id) {
      try { run.value = normalizeRun(await api.getRun(run.value.run_id)); }
      catch { run.value = null; }
    }
  }

  async function loadLoginQr() {
    loginQr.value = await withLoading("正在获取小红书登录二维码", () => api.loginQr());
    return loginQr.value;
  }

  async function saveLlmConfig(payload) {
    config.value = await withLoading("正在保存内容模型配置", () => api.updateLlmConfig(payload));
    return config.value;
  }

  async function start() {
    if (!isReady.value) throw new Error(readinessIssues.value.join("；") || "真实服务尚未就绪");
    run.value = normalizeRun(await withLoading("正在搜索近期内容并分析爆款类型", () => api.createRun(profile.value)));
    selectedTypeId.value = "";
    selectedNoteIds.value = [];
    return run.value;
  }

  async function chooseType() {
    const selection = typeMode.value === "custom"
      ? { mode: "custom", custom_text: customType.value }
      : { mode: "recommended", type_id: selectedTypeId.value };
    run.value = normalizeRun(await withLoading("正在验证类型并筛选 8 篇真实笔记", () => api.selectType(run.value.run_id, selection)));
    selectedNoteIds.value = [];
    return run.value;
  }

  function toggleNote(noteId) {
    const index = selectedNoteIds.value.indexOf(noteId);
    if (index >= 0) selectedNoteIds.value.splice(index, 1);
    else if (selectedNoteIds.value.length < 4) selectedNoteIds.value.push(noteId);
  }

  async function chooseNotes() {
    run.value = normalizeRun(await withLoading("正在拆解参考结构并生成原创内容", () => api.selectNotes(run.value.run_id, selectedNoteIds.value)));
    activeTitleIndex.value = 0;
    activeCoverIndex.value = 0;
    return run.value;
  }

  async function optimizeReview(issueIndexes = null) {
    if (!run.value?.run_id || !run.value?.draft) return null;
    const draftPayload = {
      ...run.value.draft,
      selected_title: currentTitle.value,
      selected_cover: currentCover.value,
    };
    run.value = normalizeRun(await withLoading(
      issueIndexes?.length === 1 ? "正在按审核建议优化文案" : "正在优化全部审核建议",
      () => api.optimizeReview(run.value.run_id, {
        issue_indexes: issueIndexes,
        draft: draftPayload,
      }),
    ));
    const titleIndex = run.value.draft?.title_options?.indexOf(run.value.draft.selected_title) ?? -1;
    const coverIndex = run.value.draft?.cover_options?.indexOf(run.value.draft.selected_cover) ?? -1;
    activeTitleIndex.value = titleIndex >= 0 ? titleIndex : 0;
    activeCoverIndex.value = coverIndex >= 0 ? coverIndex : 0;
    return run.value;
  }

  async function publishRun(payload) {
    if (!run.value?.run_id || !publishPayload.value) return null;
    run.value = normalizeRun(await withLoading(
      "正在准备图片并发布到小红书",
      () => api.publish(run.value.run_id, {
        confirmed: true,
        title: payload.title,
        content: payload.content,
        topics: payload.topics,
        images: payload.images,
        visibility: payload.visibility || "公开可见",
        is_original: Boolean(payload.is_original),
      }),
    ));
    return run.value;
  }

  function updateBody(value) { if (run.value?.draft) run.value.draft.body = value; }
  function reset() {
    run.value = null; selectedTypeId.value = ""; selectedNoteIds.value = [];
    customType.value = ""; typeMode.value = "recommended"; error.value = "";
  }

  return {
    profile, run, config, loginQr, loading, loadingLabel, error, selectedTypeId, selectedNoteIds,
    customType, typeMode, activeTitleIndex, activeCoverIndex, trendTypes, notes, draft,
    review, publishResult, isReady, readinessIssues, currentTitle, currentCover, publishPayload, publishText,
    loadConfig, loadLoginQr, saveLlmConfig, start, chooseType, toggleNote, chooseNotes, optimizeReview, publishRun, updateBody, reset,
  };
});
