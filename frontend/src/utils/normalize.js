export function valueText(value) {
  if (value == null) return "";
  if (typeof value === "string") return value.trim();
  if (["number", "boolean"].includes(typeof value)) return String(value);
  if (Array.isArray(value)) return value.map(valueText).filter(Boolean).join("\n\n");
  if (typeof value === "object") return Object.values(value).map(valueText).filter(Boolean).join("\n\n");
  return String(value).trim();
}

export function assetUrl(value) {
  const url = valueText(value);
  if (url.startsWith("http://") && url.includes("xhscdn.com/")) {
    return `https://${url.slice("http://".length)}`;
  }
  return url;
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
  const visualPages = Array.isArray(draft.visual_pages)
    ? draft.visual_pages.filter((page) => page && typeof page === "object" && valueText(page.image_url)).map((page) => ({
      ...page,
      image_key: valueText(page.image_key),
      image_url: assetUrl(page.image_url),
      source_note_id: valueText(page.source_note_id),
      source_note_title: valueText(page.source_note_title),
      source_url: valueText(page.source_url),
      source_image_index: Number(page.source_image_index) || 0,
      role: valueText(page.role),
      overlay_text: valueText(page.overlay_text),
      caption: valueText(page.caption),
      layout: valueText(page.layout),
    })).slice(0, 9)
    : [];
  return {
    ...draft,
    title_options: stringList(draft.title_options, ["title", "text", "value", "content"]).slice(0, 5),
    cover_options: stringList(draft.cover_options, ["text", "title", "copy", "content"]).slice(0, 3),
    body: valueText(draft.body),
    cta: valueText(draft.cta),
    tags: stringList(draft.tags, ["tag", "name", "topic", "text"]).map((tag) => tag.replace(/^#/, "")).slice(0, 10),
    storyboard: stringList(draft.storyboard, ["scene", "shot", "visual", "copy", "description", "content", "text"]).slice(0, 12),
    strategies: stringList(draft.strategies, ["strategy", "title", "detail", "description", "content", "text"]).slice(0, 8),
    visual_pages: visualPages,
  };
}

export function normalizeRun(value) {
  if (!value || typeof value !== "object") return null;
  return {
    ...value,
    draft: normalizeDraft(value.draft),
    trend_types: Array.isArray(value.trend_types) ? value.trend_types : [],
    candidate_notes: Array.isArray(value.candidate_notes) ? value.candidate_notes.map((note) => ({
      ...note,
      cover_url: assetUrl(note.cover_url),
      image_urls: Array.isArray(note.image_urls) ? note.image_urls.map(assetUrl).filter(Boolean) : [],
    })) : [],
    selected_note_ids: Array.isArray(value.selected_note_ids) ? value.selected_note_ids : [],
    review: value.review ? {
      ...value.review,
      issues: Array.isArray(value.review.issues) ? value.review.issues : [],
    } : null,
  };
}
