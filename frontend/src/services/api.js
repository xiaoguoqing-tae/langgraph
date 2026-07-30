async function request(path, options = {}) {
  const response = await fetch(`/api${path}`, {
    headers: { "Content-Type": "application/json", ...(options.headers || {}) },
    ...options,
  });
  const payload = await response.json().catch(() => ({}));
  if (!response.ok) {
    const detail = Array.isArray(payload.detail)
      ? payload.detail.map((item) => item.msg || String(item)).join("；")
      : payload.detail;
    throw new Error(detail || `请求失败 (${response.status})`);
  }
  return payload;
}

export const api = {
  config: () => request("/config/status"),
  updateLlmConfig: (config) => request("/config/llm", { method: "PUT", body: JSON.stringify(config) }),
  loginQr: () => request("/config/login/qrcode"),
  createRun: (profile) => request("/runs", { method: "POST", body: JSON.stringify({ profile }) }),
  getRun: (runId) => request(`/runs/${runId}`),
  selectType: (runId, selection) => request(`/runs/${runId}/type`, { method: "POST", body: JSON.stringify(selection) }),
  selectNotes: (runId, noteIds) => request(`/runs/${runId}/notes`, { method: "POST", body: JSON.stringify({ note_ids: noteIds }) }),
  optimizeReview: (runId, payload) => request(`/runs/${runId}/optimize`, { method: "POST", body: JSON.stringify(payload) }),
  publish: (runId, payload) => request(`/runs/${runId}/publish`, { method: "POST", body: JSON.stringify(payload) }),
};
