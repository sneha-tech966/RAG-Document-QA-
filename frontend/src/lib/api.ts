export interface DocItem {
  doc_id: string;
  name: string;
  pages: number;
  chunks: number;
  status: string;
}

export interface ChunkItem {
  chunk_id: string;
  source_doc: string;
  page: number;
  text: string;
  score: number;
  rerank_score?: number;
  old_rank?: number;
  new_rank?: number;
}

export interface CitationItem {
  doc_id: string;
  doc_name: string;
  page: number;
  chunk_id: string;
  passage: string;
}

function authHeaders(token: string | null, isDemo: boolean): Record<string, string> {
  if (isDemo || !token) return { "X-Demo-Mode": "true" };
  return { Authorization: `Bearer ${token}` };
}

export async function fetchDocuments(token: string | null, isDemo: boolean): Promise<DocItem[]> {
  const res = await fetch("/api/documents", { headers: authHeaders(token, isDemo) });
  if (!res.ok) throw new Error(`Failed to load documents (${res.status})`);
  return res.json();
}

export async function uploadDocument(
  file: File,
  token: string | null,
  isDemo: boolean
): Promise<DocItem> {
  const form = new FormData();
  form.append("file", file);
  const res = await fetch("/api/documents/upload", {
    method: "POST",
    headers: authHeaders(token, isDemo),
    body: form,
  });
  if (!res.ok) {
    const err = await res.json().catch(() => ({}));
    throw new Error(err.detail || `Upload failed (${res.status})`);
  }
  return res.json();
}

export async function deleteDocument(
  docId: string,
  token: string | null,
  isDemo: boolean
): Promise<void> {
  const res = await fetch(`/api/documents/${docId}`, {
    method: "DELETE",
    headers: authHeaders(token, isDemo),
  });
  if (!res.ok) {
    const err = await res.json().catch(() => ({}));
    throw new Error(err.detail || `Delete failed (${res.status})`);
  }
}

export interface AskCallbacks {
  onRetrieve: (data: { latency_ms: number; chunks: ChunkItem[] }) => void;
  onRerank: (data: { latency_ms: number; skipped?: boolean; chunks: ChunkItem[] }) => void;
  onGate: (data: { passed: boolean; best_score: number; threshold: number; latency_ms: number }) => void;
  onToken: (data: { text: string }) => void;
  onRefusal: (data: { message: string; closest_passages: ChunkItem[] }) => void;
  onDone: (data: { latency_ms: number; input_tokens: number; output_tokens: number; citations: CitationItem[] }) => void;
  onError: (data: { message: string }) => void;
}

export async function streamAsk(
  question: string,
  useReranker: boolean,
  token: string | null,
  isDemo: boolean,
  cb: AskCallbacks
): Promise<void> {
  const res = await fetch("/api/ask", {
    method: "POST",
    headers: {
      "Content-Type": "application/json",
      ...authHeaders(token, isDemo),
    },
    body: JSON.stringify({ question, use_reranker: useReranker }),
  });

  if (!res.ok || !res.body) {
    const err = await res.json().catch(() => ({}));
    throw new Error(err.detail || `Request failed (${res.status})`);
  }

  const reader = res.body.getReader();
  const decoder = new TextDecoder();
  let buffer = "";

  while (true) {
    const { done, value } = await reader.read();
    if (done) break;
    buffer += decoder.decode(value, { stream: true });

    const parts = buffer.split("\n\n");
    buffer = parts.pop() || "";

    for (const part of parts) {
      let eventName = "message";
      let dataStr = "";
      for (const line of part.split("\n")) {
        if (line.startsWith("event: ")) eventName = line.slice(7).trim();
        if (line.startsWith("data: ")) dataStr = line.slice(6).trim();
      }
      if (!dataStr) continue;
      const payload = JSON.parse(dataStr);
      if (eventName === "retrieve") cb.onRetrieve(payload);
      else if (eventName === "rerank") cb.onRerank(payload);
      else if (eventName === "gate") cb.onGate(payload);
      else if (eventName === "token") cb.onToken(payload);
      else if (eventName === "refusal") cb.onRefusal(payload);
      else if (eventName === "done") cb.onDone(payload);
      else if (eventName === "error") cb.onError(payload);
    }
  }
}
