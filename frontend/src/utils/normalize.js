export function valueText(value) {
  if (value == null) return "";
  if (typeof value === "string") return value.trim();
  if (["number", "boolean"].includes(typeof value)) return String(value);
  if (Array.isArray(value)) return value.map(valueText).filter(Boolean).join("\n\n");
  if (typeof value === "object") return Object.values(value).map(valueText).filter(Boolean).join("\n\n");
  return String(value).trim();
}

export function stringList(value, keys) {
  if (value == null) return [];
  if (typeof value === "string") {
    const lines = value.split(/\r?\n/).map((item) => item.replace(/^[\s\-•]+/, "").trim()).filter(Boolean);
    return lines.length ? lines : [value.trim()].filter(Boolean);
  }
  if (!Array.isArray(value) && typeof value === "object") {
    const container = ["items", "options", "list", "values"].find((key) => value[key] != null);
    if (container) return stringList(value[container], keys);
    if (!keys.some((key) => value[key] != null)) return stringList(Object.values(value), keys);
  }
  const items = Array.isArray(value) ? value : [value];
  return [...new Set(items.map((item) => {
    if (!item || typeof item !== "object" || Array.isArray(item)) return valueText(item);
    return [...new Set(keys.map((key) => valueText(item[key])).filter(Boolean))].join("：");
  }).filter(Boolean))];
}

export function normalizeDraft(draft) {
  if (!draft || typeof draft !== "object") return null;
  return {
    ...draft,
    title_options: stringList(draft.title_options, ["title", "text", "value", "content"]).slice(0, 5),
    cover_options: stringList(draft.cover_options, ["text", "title", "copy", "content"]).slice(0, 3),
    body: valueText(draft.body),
    cta: valueText(draft.cta),
    tags: stringList(draft.tags, ["tag", "name", "topic", "text"]).map((tag) => tag.replace(/^#/, "")).slice(0, 10),
    storyboard: stringList(draft.storyboard, ["scene", "shot", "visual", "copy", "description", "content", "text"]).slice(0, 12),
    strategies: stringList(draft.strategies, ["strategy", "title", "detail", "description", "content", "text"]).slice(0, 8),
  };
}

export function normalizeRun(value) {
  if (!value || typeof value !== "object") return null;
  return {
    ...value,
    draft: normalizeDraft(value.draft),
    trend_types: Array.isArray(value.trend_types) ? value.trend_types : [],
    candidate_notes: Array.isArray(value.candidate_notes) ? value.candidate_notes : [],
    selected_note_ids: Array.isArray(value.selected_note_ids) ? value.selected_note_ids : [],
    review: value.review ? {
      ...value.review,
      issues: Array.isArray(value.review.issues) ? value.review.issues : [],
    } : null,
  };
}
