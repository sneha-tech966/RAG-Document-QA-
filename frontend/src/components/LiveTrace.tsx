import { motion, useReducedMotion } from "framer-motion";
import { ChevronDown, ChevronRight } from "lucide-react";
import { useState } from "react";
import { ChunkItem } from "../lib/api";

export interface TraceState {
  retrieved: ChunkItem[];
  reranked: ChunkItem[];
  retrieveMs?: number;
  rerankMs?: number;
  gateMs?: number;
  gatePassed?: boolean;
  bestScore?: number;
  threshold?: number;
  done?: boolean;
}

export function LiveTrace({ trace }: { trace: TraceState }) {
  const [expanded, setExpanded] = useState(false);
  const reduceMotion = useReducedMotion();

  const tiles = trace.reranked.length > 0 ? trace.reranked : trace.retrieved.slice(0, 20);
  const topIds = new Set(trace.reranked.slice(0, 5).map((c) => c.chunk_id));

  const gaugePct =
    trace.bestScore !== undefined && trace.threshold !== undefined
      ? Math.max(0, Math.min(100, ((trace.bestScore + 5) / 10) * 100))
      : 0;

  return (
    <div className="mb-3 rounded-lg border border-slate-200 bg-white p-3 text-xs dark:border-slate-700 dark:bg-slate-800">
      <button
        type="button"
        onClick={() => setExpanded((v) => !v)}
        className="flex w-full items-center justify-between text-left font-medium"
      >
        <div className="flex flex-wrap items-center gap-2">
          {expanded ? <ChevronDown className="h-4 w-4" /> : <ChevronRight className="h-4 w-4" />}
          <span>Retrieve 20 ({trace.retrieveMs ?? "..."}ms)</span>
          <span className="text-slate-400">&gt;</span>
          <span>Re-rank 5 ({trace.rerankMs ?? "..."}ms)</span>
          <span className="text-slate-400">&gt;</span>
          <span
            className={
              trace.gatePassed === undefined
                ? ""
                : trace.gatePassed
                ? "text-desk-pass font-semibold"
                : "text-desk-refuse font-semibold"
            }
          >
            Gate ({trace.gateMs ?? "..."}ms)
          </span>
          <span className="text-slate-400">&gt;</span>
          <span>Generate</span>
        </div>
      </button>

      {expanded && (
        <div className="mt-3 space-y-3 border-t border-slate-100 pt-3 dark:border-slate-700">
          {/* 20 passage tiles */}
          <div className="flex flex-wrap gap-1.5">
            {trace.retrieved.slice(0, 20).map((c, idx) => {
              const kept = trace.reranked.length === 0 || topIds.has(c.chunk_id);
              return (
                <motion.div
                  key={c.chunk_id || idx}
                  layout={!reduceMotion}
                  transition={{ duration: 0.25 }}
                  title={`${c.source_doc} p.${c.page} (sim=${c.score})`}
                  className={`h-5 w-4 rounded-sm ${
                    kept
                      ? "bg-desk-primary opacity-100"
                      : "bg-slate-300 opacity-35 dark:bg-slate-600"
                  }`}
                />
              );
            })}
          </div>

          {/* Gate gauge */}
          {trace.bestScore !== undefined && trace.threshold !== undefined && (
            <div>
              <div className="mb-1 flex justify-between text-[11px] text-slate-500">
                <span>
                  Gate: best score <strong>{trace.bestScore.toFixed(2)}</strong> vs threshold{" "}
                  <strong>{trace.threshold.toFixed(2)}</strong>
                </span>
                <span className={trace.gatePassed ? "text-desk-pass" : "text-desk-refuse"}>
                  {trace.gatePassed ? "PASS" : "REFUSE"}
                </span>
              </div>
              <div className="h-2 w-full overflow-hidden rounded-full bg-slate-200 dark:bg-slate-700">
                <div
                  className={`h-full transition-all duration-300 ${
                    trace.gatePassed ? "bg-desk-pass" : "bg-desk-refuse"
                  }`}
                  style={{ width: `${gaugePct}%` }}
                />
              </div>
            </div>
          )}

          {/* Top chunks details */}
          <div className="space-y-1.5">
            {tiles.slice(0, 5).map((c, i) => (
              <div
                key={c.chunk_id || i}
                className="rounded border border-slate-100 bg-desk-bg p-2 dark:border-slate-700 dark:bg-slate-900"
              >
                <div className="flex items-center justify-between font-semibold">
                  <span>
                    #{c.new_rank ?? i + 1} {c.source_doc} (p.{c.page})
                    {c.old_rank && c.new_rank ? ` · rank ${c.old_rank} → ${c.new_rank}` : ""}
                  </span>
                  <span>
                    dense: {c.score}
                    {c.rerank_score !== undefined ? ` | rerank: ${c.rerank_score}` : ""}
                  </span>
                </div>
                <p className="mt-1 line-clamp-2 font-serif text-slate-600 dark:text-slate-300">
                  {c.text}
                </p>
              </div>
            ))}
          </div>
        </div>
      )}
    </div>
  );
}
