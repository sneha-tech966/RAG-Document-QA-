import { Moon, Sun, Trash2, Upload, X } from "lucide-react";
import { useEffect, useState } from "react";
import { Link } from "react-router-dom";
import { LiveTrace, TraceState } from "../components/LiveTrace";
import { PdfViewer } from "../components/PdfViewer";
import {
  CitationItem,
  DocItem,
  deleteDocument,
  fetchDocuments,
  streamAsk,
  uploadDocument,
} from "../lib/api";
import { useAuth } from "../lib/auth";

interface Message {
  id: string;
  question: string;
  answer: string;
  trace?: TraceState;
  citations?: CitationItem[];
  refusal?: { message: string; closest_passages: any[] };
  error?: string;
}

const EXAMPLE_QUESTIONS = [
  "What are the five key stages of RAG?",
  "What does the retriever do in RAG?",
  "What is the capital of Mars?",
];

export function ResearchDesk() {
  const { token, isDemo } = useAuth();
  const [dark, setDark] = useState(false);
  const [docs, setDocs] = useState<DocItem[]>([]);
  const [useReranker, setUseReranker] = useState(true);
  const [uploading, setUploading] = useState(false);
  const [question, setQuestion] = useState("");
  const [asking, setAsking] = useState(false);
  const [messages, setMessages] = useState<Message[]>([]);
  const [activeCitation, setActiveCitation] = useState<CitationItem | null>(null);
  const [mobilePdfOpen, setMobilePdfOpen] = useState(false);

  useEffect(() => {
    document.documentElement.classList.toggle("dark", dark);
  }, [dark]);

  useEffect(() => {
    fetchDocuments(token, isDemo)
      .then((loaded) => {
        setDocs(loaded);
        if (loaded.length > 0 && !activeCitation) {
          setActiveCitation({
            doc_id: loaded[0].doc_id,
            doc_name: loaded[0].name,
            page: 1,
            chunk_id: "",
            passage: "",
          });
        }
      })
      .catch(() => {});
  }, [token, isDemo]);

  const handleUpload = async (files: FileList) => {
    setUploading(true);
    try {
      for (const file of Array.from(files)) {
        const created = await uploadDocument(file, token, isDemo);
        setDocs((prev) => [...prev, created]);
      }
    } catch (err: any) {
      alert(err.message);
    } finally {
      setUploading(false);
    }
  };

  const handleDelete = async (docId: string) => {
    try {
      await deleteDocument(docId, token, isDemo);
      setDocs((prev) => prev.filter((d) => d.doc_id !== docId));
    } catch (err: any) {
      alert(err.message);
    }
  };

  const handleAsk = async (qText?: string) => {
    const q = (qText ?? question).trim();
    if (!q || asking) return;
    setQuestion("");
    setAsking(true);

    const msgId = Date.now().toString();
    setMessages((prev) => [
      ...prev,
      { id: msgId, question: q, answer: "", trace: { retrieved: [], reranked: [] } },
    ]);

    const updateMsg = (updater: (m: Message) => Message) => {
      setMessages((prev) => prev.map((m) => (m.id === msgId ? updater(m) : m)));
    };

    try {
      await streamAsk(q, useReranker, token, isDemo, {
        onRetrieve: (d) =>
          updateMsg((m) => ({
            ...m,
            trace: { ...m.trace!, retrieved: d.chunks, retrieveMs: d.latency_ms },
          })),
        onRerank: (d) =>
          updateMsg((m) => ({
            ...m,
            trace: { ...m.trace!, reranked: d.chunks, rerankMs: d.latency_ms },
          })),
        onGate: (d) =>
          updateMsg((m) => ({
            ...m,
            trace: {
              ...m.trace!,
              gatePassed: d.passed,
              bestScore: d.best_score,
              threshold: d.threshold,
              gateMs: d.latency_ms,
            },
          })),
        onToken: (d) => updateMsg((m) => ({ ...m, answer: m.answer + d.text })),
        onRefusal: (d) =>
          updateMsg((m) => ({ ...m, refusal: d, trace: { ...m.trace!, done: true } })),
        onDone: (d) =>
          updateMsg((m) => ({
            ...m,
            citations: d.citations,
            trace: { ...m.trace!, done: true },
          })),
        onError: (d) =>
          updateMsg((m) => ({ ...m, error: d.message, trace: { ...m.trace!, done: true } })),
      });
    } catch (err: any) {
      updateMsg((m) => ({ ...m, error: err.message }));
    } finally {
      setAsking(false);
    }
  };

  const activeFileUrl = activeCitation ? `/api/documents/${activeCitation.doc_id}/file` : null;

  return (
    <div className="flex h-screen flex-col bg-desk-bg text-desk-text dark:bg-slate-950 dark:text-slate-100">
      {/* Top Bar (56px) */}
      <header className="flex h-14 shrink-0 items-center justify-between border-b border-slate-200 bg-white px-5 dark:border-slate-800 dark:bg-slate-900">
        <div className="flex items-center gap-4">
          <Link to="/" className="font-semibold">
            Grounded Doc Q&amp;A
          </Link>
          {isDemo && (
            <span className="rounded bg-desk-evidence px-2 py-0.5 text-xs font-semibold text-desk-text">
              Demo Mode (Read-only)
            </span>
          )}
        </div>
        <div className="flex items-center gap-4 text-sm">
          <Link to="/eval" className="hover:underline">
            Evaluation
          </Link>
          <button
            type="button"
            onClick={() => setDark((d) => !d)}
            aria-label="Toggle dark mode"
            className="rounded p-1.5 hover:bg-slate-100 dark:hover:bg-slate-800"
          >
            {dark ? <Sun className="h-4 w-4" /> : <Moon className="h-4 w-4" />}
          </button>
        </div>
      </header>

      {/* 3-Pane Body */}
      <div className="grid flex-1 overflow-hidden md:grid-cols-[260px_1fr_420px]">
        {/* Left: Document Library */}
        <aside className="hidden flex-col border-r border-slate-200 bg-white p-4 dark:border-slate-800 dark:bg-slate-900 md:flex">
          <h2 className="text-xs font-semibold uppercase tracking-wider text-slate-500">
            Document Library
          </h2>
          {!isDemo && (
            <label className="mt-3 flex cursor-pointer flex-col items-center justify-center rounded-md border border-dashed border-slate-300 p-4 text-center text-xs hover:border-desk-primary">
              <Upload className="mb-1 h-4 w-4 text-desk-primary" />
              <span>{uploading ? "Indexing..." : "Drop PDF/TXT/MD here"}</span>
              <input
                type="file"
                multiple
                className="hidden"
                accept=".pdf,.txt,.md,.html"
                onChange={(e) => e.target.files?.length && handleUpload(e.target.files)}
              />
            </label>
          )}

          <div className="mt-4 flex-1 space-y-2 overflow-auto">
            {docs.map((d) => (
              <div
                key={d.doc_id}
                className="flex items-center justify-between rounded-md border border-slate-200 p-2.5 text-xs dark:border-slate-700"
              >
                <div className="min-w-0">
                  <p className="truncate font-medium">{d.name}</p>
                  <p className="text-slate-500">
                    {d.pages} pages · {d.chunks} chunks
                  </p>
                </div>
                {!isDemo && (
                  <button
                    type="button"
                    onClick={() => handleDelete(d.doc_id)}
                    aria-label={`Delete ${d.name}`}
                    className="ml-2 text-slate-400 hover:text-desk-refuse"
                  >
                    <Trash2 className="h-3.5 w-3.5" />
                  </button>
                )}
              </div>
            ))}
          </div>

          <div className="mt-4 border-t border-slate-200 pt-3 dark:border-slate-800">
            <label className="flex items-center justify-between text-xs font-medium">
              <span>Cross-Encoder Re-ranker</span>
              <input
                type="checkbox"
                checked={useReranker}
                onChange={(e) => setUseReranker(e.target.checked)}
                className="h-4 w-4 accent-desk-primary"
              />
            </label>
          </div>
        </aside>

        {/* Centre: Conversation */}
        <main className="flex flex-col overflow-hidden">
          <div className="flex-1 space-y-6 overflow-auto p-6">
            {messages.length === 0 ? (
              <div className="mx-auto max-w-[640px] py-10 text-center">
                <svg viewBox="0 0 360 80" className="mx-auto mb-6 h-16 max-h-16 max-w-[360px]" fill="none">
                  <rect x="10" y="15" width="80" height="50" rx="6" stroke="#94A3B8" strokeWidth="1.5" />
                  <text x="50" y="44" textAnchor="middle" fill="currentColor" fontSize="11">Document</text>
                  <path d="M95 40 H130" stroke="#2F54EB" strokeWidth="1.5" />
                  <rect x="135" y="15" width="80" height="50" rx="6" stroke="#94A3B8" strokeWidth="1.5" />
                  <text x="175" y="44" textAnchor="middle" fill="currentColor" fontSize="11">Passages</text>
                  <path d="M220 40 H255" stroke="#2F54EB" strokeWidth="1.5" />
                  <rect x="260" y="15" width="90" height="50" rx="6" fill="#FFE45C" />
                  <text x="305" y="44" textAnchor="middle" fill="#16213A" fontSize="11" fontWeight="600">Cited Answer</text>
                </svg>
                <p className="text-sm text-slate-600 dark:text-slate-300">
                  Ask a question grounded in your documents, or try an example:
                </p>
                <div className="mt-4 flex flex-wrap justify-center gap-2">
                  {EXAMPLE_QUESTIONS.map((q) => (
                    <button
                      key={q}
                      type="button"
                      onClick={() => handleAsk(q)}
                      className="rounded-full border border-slate-200 bg-white px-4 py-2 text-xs font-medium hover:border-desk-primary dark:border-slate-700 dark:bg-slate-900"
                    >
                      {q}
                    </button>
                  ))}
                </div>
              </div>
            ) : (
              messages.map((m) => (
                <div key={m.id} className="space-y-2">
                  <div className="ml-auto max-w-xl rounded-lg bg-desk-primary px-4 py-2.5 text-sm text-white">
                    {m.question}
                  </div>
                  {m.error && (
                    <div className="rounded-md border border-desk-refuse/40 bg-desk-refuse/10 p-3 text-sm text-desk-refuse">
                      <strong>Error:</strong> {m.error}
                    </div>
                  )}
                  {m.refusal ? (
                    <div className="rounded-lg border border-desk-refuse/40 bg-white p-4 dark:bg-slate-900">
                      <p className="font-semibold text-desk-refuse">{m.refusal.message}</p>
                      <p className="mt-2 text-xs text-slate-500">Closest passages:</p>
                      <div className="mt-2 space-y-1.5">
                        {m.refusal.closest_passages.map((p, i) => (
                          <div key={i} className="rounded bg-desk-bg p-2 text-xs dark:bg-slate-800">
                            <span className="font-semibold">
                              {p.source_doc} (p.{p.page})
                            </span>{" "}
                            · score {p.rerank_score ?? p.score}
                          </div>
                        ))}
                      </div>
                    </div>
                  ) : (
                    m.answer && (
                      <div className="rounded-lg border border-slate-200 bg-white p-4 dark:border-slate-700 dark:bg-slate-900">
                        <p className="whitespace-pre-wrap text-sm leading-relaxed">{m.answer}</p>
                        {m.citations && m.citations.length > 0 && (
                          <div className="mt-3 flex flex-wrap gap-2">
                            {m.citations.map((c, idx) => (
                              <button
                                key={idx}
                                type="button"
                                onClick={() => {
                                  setActiveCitation(c);
                                  setMobilePdfOpen(true);
                                }}
                                className="rounded bg-desk-evidence px-2 py-0.5 text-xs font-semibold text-desk-text hover:brightness-95"
                              >
                                [{c.doc_name}, p.{c.page}]
                              </button>
                            ))}
                          </div>
                        )}
                      </div>
                    )
                  )}
                  {m.trace && <LiveTrace trace={m.trace} />}
                </div>
              ))
            )}
          </div>

          <form
            onSubmit={(e) => {
              e.preventDefault();
              handleAsk();
            }}
            className="border-t border-slate-200 bg-white p-4 dark:border-slate-800 dark:bg-slate-900"
          >
            <div className="flex gap-2">
              <input
                type="text"
                value={question}
                onChange={(e) => setQuestion(e.target.value)}
                placeholder="Ask about your documents..."
                className="flex-1 rounded-md border border-slate-300 px-3 py-2 text-sm focus:border-desk-primary focus:outline-none dark:border-slate-700 dark:bg-slate-800"
              />
              <button
                type="submit"
                disabled={asking}
                className="rounded-md bg-desk-primary px-5 py-2 text-sm font-semibold text-white disabled:opacity-50"
              >
                {asking ? "Running..." : "Ask"}
              </button>
            </div>
          </form>
        </main>

        {/* Right: PDF Viewer */}
        <aside className="hidden border-l border-slate-200 bg-white dark:border-slate-800 dark:bg-slate-900 md:block">
          <PdfViewer fileUrl={activeFileUrl} citation={activeCitation} token={token} isDemo={isDemo} />
        </aside>
      </div>

      {/* Mobile PDF Drawer */}
      {mobilePdfOpen && (
        <div className="fixed inset-0 z-50 flex flex-col bg-white dark:bg-slate-900 md:hidden">
          <div className="flex items-center justify-between border-b p-3">
            <span className="text-sm font-semibold">Evidence Viewer</span>
            <button type="button" onClick={() => setMobilePdfOpen(false)}>
              <X className="h-5 w-5" />
            </button>
          </div>
          <div className="flex-1 overflow-auto">
            <PdfViewer fileUrl={activeFileUrl} citation={activeCitation} token={token} isDemo={isDemo} />
          </div>
        </div>
      )}
    </div>
  );
}
