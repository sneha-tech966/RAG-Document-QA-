import { useEffect, useState } from "react";
import { Bar, BarChart, Legend, ResponsiveContainer, Tooltip, XAxis, YAxis } from "recharts";
import { Navbar } from "../components/Navbar";

interface EvalSummary {
  "recall@5"?: number;
  mrr?: number;
  faithfulness_rate?: number;
  refusal_accuracy?: number;
  avg_latency_s?: number;
}

interface FailedQuestion {
  id: string;
  question: string;
  answer: string;
  correctness: number;
  correctness_rationale: string;
  faithful: number;
  faithful_rationale: string;
  latency_s: number;
}

interface EvalResponse {
  has_results: boolean;
  baseline: EvalSummary | null;
  reranked: EvalSummary | null;
  failed_questions: FailedQuestion[];
}

export function EvaluationPage() {
  const [data, setData] = useState<EvalResponse | null>(null);
  const [error, setError] = useState<string | null>(null);
  const [selectedFail, setSelectedFail] = useState<FailedQuestion | null>(null);

  useEffect(() => {
    fetch("/api/eval/results")
      .then((r) => {
        if (!r.ok) throw new Error(`Failed to load eval results (${r.status})`);
        return r.json();
      })
      .then(setData)
      .catch((e) => setError(e.message));
  }, []);

  const rows = data
    ? [
        { metric: "Recall@5", dense: data.baseline?.["recall@5"] ?? 0, reranked: data.reranked?.["recall@5"] ?? 0 },
        { metric: "MRR", dense: data.baseline?.mrr ?? 0, reranked: data.reranked?.mrr ?? 0 },
        { metric: "Faithfulness", dense: data.baseline?.faithfulness_rate ?? 0, reranked: data.reranked?.faithfulness_rate ?? 0 },
        { metric: "Refusal Acc", dense: data.baseline?.refusal_accuracy ?? 0, reranked: data.reranked?.refusal_accuracy ?? 0 },
      ]
    : [];

  return (
    <div className="min-h-screen bg-desk-bg text-desk-text dark:bg-slate-950 dark:text-slate-100">
      <Navbar />
      <main className="mx-auto max-w-6xl px-6 py-10">
        <h1 className="text-2xl font-bold">Evaluation Results</h1>
        <p className="mt-1 text-sm text-slate-600 dark:text-slate-400">
          Real measurements from sample documents comparing dense retrieval alone vs. cross-encoder re-ranking.
        </p>

        {error && (
          <div className="mt-6 rounded-md border border-desk-refuse/40 bg-desk-refuse/10 p-4 text-sm text-desk-refuse">
            {error}
          </div>
        )}

        {data && !data.has_results && (
          <div className="mt-6 rounded-lg border border-slate-200 bg-white p-8 text-center text-sm text-slate-600">
            No evaluation results found yet. Run <code>python -m eval.run_eval --split dev</code> to generate real metrics.
          </div>
        )}

        {data && data.has_results && (
          <div className="mt-8 space-y-8">
            <div className="grid gap-6 md:grid-cols-2">
              {/* Comparison Table */}
              <div className="rounded-lg border border-slate-200 bg-white p-5 dark:border-slate-800 dark:bg-slate-900">
                <h2 className="mb-4 text-sm font-semibold uppercase tracking-wider text-slate-500">
                  Dense Only vs. + Re-ranker
                </h2>
                <table className="w-full text-left text-sm">
                  <thead>
                    <tr className="border-b border-slate-200 text-xs text-slate-500 dark:border-slate-800">
                      <th className="py-2">Metric</th>
                      <th className="py-2">Dense only</th>
                      <th className="py-2">+ Re-ranker</th>
                    </tr>
                  </thead>
                  <tbody>
                    {rows.map((r) => (
                      <tr key={r.metric} className="border-b border-slate-100 dark:border-slate-800">
                        <td className="py-2.5 font-medium">{r.metric}</td>
                        <td className="py-2.5">{r.dense.toFixed(2)}</td>
                        <td className="py-2.5 font-semibold text-desk-primary">{r.reranked.toFixed(2)}</td>
                      </tr>
                    ))}
                    <tr>
                      <td className="py-2.5 font-medium">Avg Latency (s)</td>
                      <td className="py-2.5">{(data.baseline?.avg_latency_s ?? 0).toFixed(2)}</td>
                      <td className="py-2.5">{(data.reranked?.avg_latency_s ?? 0).toFixed(2)}</td>
                    </tr>
                  </tbody>
                </table>
              </div>

              {/* Recharts Bar Chart */}
              <div className="rounded-lg border border-slate-200 bg-white p-5 dark:border-slate-800 dark:bg-slate-900">
                <h2 className="mb-4 text-sm font-semibold uppercase tracking-wider text-slate-500">
                  Metric Comparison
                </h2>
                <div className="h-64">
                  <ResponsiveContainer width="100%" height="100%">
                    <BarChart data={rows}>
                      <XAxis dataKey="metric" tick={{ fontSize: 12 }} />
                      <YAxis domain={[0, 1]} tick={{ fontSize: 12 }} />
                      <Tooltip />
                      <Legend />
                      <Bar dataKey="dense" name="Dense only" fill="#94A3B8" radius={[4, 4, 0, 0]} />
                      <Bar dataKey="reranked" name="+ Re-ranker" fill="#2F54EB" radius={[4, 4, 0, 0]} />
                    </BarChart>
                  </ResponsiveContainer>
                </div>
              </div>
            </div>

            {/* Failed Questions */}
            <div className="rounded-lg border border-slate-200 bg-white p-5 dark:border-slate-800 dark:bg-slate-900">
              <h2 className="mb-4 text-sm font-semibold uppercase tracking-wider text-slate-500">
                Failed / Low-Scoring Questions
              </h2>
              {data.failed_questions.length === 0 ? (
                <p className="text-sm text-desk-pass">No failed questions in the latest re-ranked run.</p>
              ) : (
                <table className="w-full text-left text-sm">
                  <thead>
                    <tr className="border-b border-slate-200 text-xs text-slate-500 dark:border-slate-800">
                      <th className="py-2">Question</th>
                      <th className="py-2">Correctness</th>
                      <th className="py-2">Faithful</th>
                      <th className="py-2">Trace</th>
                    </tr>
                  </thead>
                  <tbody>
                    {data.failed_questions.map((fq) => (
                      <tr key={fq.id} className="border-b border-slate-100 dark:border-slate-800">
                        <td className="py-2.5">{fq.question}</td>
                        <td className="py-2.5">{fq.correctness}/5</td>
                        <td className="py-2.5">{fq.faithful ? "Yes" : "No"}</td>
                        <td className="py-2.5">
                          <button
                            type="button"
                            onClick={() => setSelectedFail(fq)}
                            className="text-desk-primary hover:underline"
                          >
                            Open &rsaquo;
                          </button>
                        </td>
                      </tr>
                    ))}
                  </tbody>
                </table>
              )}
            </div>
          </div>
        )}

        {selectedFail && (
          <div className="fixed inset-0 z-50 flex items-center justify-center bg-black/50 p-4">
            <div className="max-w-lg rounded-lg bg-white p-6 text-desk-text shadow-xl dark:bg-slate-900 dark:text-slate-100">
              <h3 className="font-bold">{selectedFail.question}</h3>
              <p className="mt-2 text-sm">
                <strong>Answer:</strong> {selectedFail.answer}
              </p>
              <p className="mt-2 text-xs text-slate-600 dark:text-slate-300">
                <strong>Correctness ({selectedFail.correctness}/5):</strong> {selectedFail.correctness_rationale}
              </p>
              <p className="mt-1 text-xs text-slate-600 dark:text-slate-300">
                <strong>Faithfulness ({selectedFail.faithful}):</strong> {selectedFail.faithful_rationale}
              </p>
              <button
                type="button"
                onClick={() => setSelectedFail(null)}
                className="mt-4 rounded-md bg-desk-primary px-4 py-1.5 text-sm font-semibold text-white"
              >
                Close
              </button>
            </div>
          </div>
        )}
      </main>
    </div>
  );
}
