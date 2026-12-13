import { motion } from "framer-motion";
import { useState } from "react";
import { Link } from "react-router-dom";
import { IsometricScene } from "../components/IsometricScene";
import { Navbar } from "../components/Navbar";

const DEMO_CITATIONS = [
  {
    label: "doc 2.pdf, p.1",
    passage:
      "The five key stages within RAG are Loading, Indexing, Storing, Querying, and Evaluation.",
  },
  {
    label: "doc 3.pdf, p.11",
    passage:
      "Given a user input, relevant splits are retrieved from storage using a retriever before generation.",
  },
];

const STEPS = [
  { title: "1. Retrieve 20", desc: "Dense search with bge-small-en-v1.5 over your isolated index." },
  { title: "2. Re-rank 5", desc: "Cross-encoder ms-marco-MiniLM-L-6-v2 scores query + passage jointly." },
  { title: "3. Confidence Gate", desc: "Refuses automatically when top score is below threshold." },
  { title: "4. Cited Answer", desc: "Gemini answers strictly from context with [doc, p.X] chips." },
];

export function LandingPage() {
  const [activeDemoIdx, setActiveDemoIdx] = useState(0);

  return (
    <div className="min-h-screen bg-[#F5F7FA] text-[#16213A]">
      {/* Hero */}
      <section className="flex min-h-[100svh] flex-col justify-between bg-gradient-to-b from-[#1B1250] to-[#3B1F8F] text-white">
        <Navbar darkHero />

        <main className="mx-auto flex w-full max-w-6xl flex-1 flex-col items-center justify-between px-6 pt-8 pb-6 text-center">
          <div className="max-w-3xl">
            <h1 className="text-4xl font-bold leading-[1.08] tracking-tight text-white sm:text-[56px]">
              Every answer shows its evidence
            </h1>
            <p className="mx-auto mt-4 max-w-xl text-base text-slate-200">
              Grounded Document Q&amp;A with cross-encoder re-ranking, confidence gating, and
              clickable PDF citations.
            </p>
            <div className="mt-7 flex flex-wrap items-center justify-center gap-5">
              <Link
                to="/app?demo=true"
                className="rounded-full bg-[#FFA62B] px-7 py-3 text-sm font-semibold text-[#16213A] no-underline shadow-md transition hover:brightness-105"
              >
                Try the demo
              </Link>
              <Link
                to="/login"
                className="text-sm font-medium text-white/90 no-underline hover:text-white"
              >
                Create account
              </Link>
            </div>
          </div>

          <div className="mt-6 w-full">
            <IsometricScene />
          </div>
        </main>
      </section>

      {/* Interactive Citation Demo */}
      <section className="mx-auto max-w-5xl px-6 py-16">
        <p className="text-xs font-semibold uppercase tracking-wider text-[#2F54EB]">
          Interactive Demo (Sample Output)
        </p>
        <div className="mt-3 grid gap-6 rounded-xl border border-slate-200 bg-white p-6 md:grid-cols-2">
          <div>
            <p className="text-xs font-semibold uppercase text-slate-400">Answer</p>
            <p className="mt-2 text-base leading-relaxed">
              RAG pipelines organize document Q&amp;A into five stages{" "}
              <button
                type="button"
                onClick={() => setActiveDemoIdx(0)}
                className={`rounded px-1.5 py-0.5 text-xs font-semibold ${
                  activeDemoIdx === 0 ? "bg-[#FFE45C] text-[#16213A]" : "bg-slate-100"
                }`}
              >
                [doc 2.pdf, p.1]
              </button>{" "}
              and fetch relevant splits with a retriever before generation{" "}
              <button
                type="button"
                onClick={() => setActiveDemoIdx(1)}
                className={`rounded px-1.5 py-0.5 text-xs font-semibold ${
                  activeDemoIdx === 1 ? "bg-[#FFE45C] text-[#16213A]" : "bg-slate-100"
                }`}
              >
                [doc 3.pdf, p.11]
              </button>
              .
            </p>
          </div>
          <div className="rounded-lg border border-slate-200 bg-[#F5F7FA] p-4">
            <p className="text-xs font-semibold text-slate-500">
              Supporting Passage — {DEMO_CITATIONS[activeDemoIdx].label}
            </p>
            <p className="mt-2 font-serif text-base leading-relaxed">
              <mark className="bg-[#FFE45C] px-1 py-0.5">
                {DEMO_CITATIONS[activeDemoIdx].passage}
              </mark>
            </p>
          </div>
        </div>
      </section>

      {/* How it works */}
      <section id="how-it-works" className="mx-auto max-w-5xl px-6 pb-20">
        <h2 className="text-2xl font-bold">How it works</h2>
        <div className="mt-6 grid gap-5 md:grid-cols-4">
          {STEPS.map((s, i) => (
            <motion.div
              key={s.title}
              initial={{ opacity: 0, y: 12 }}
              whileInView={{ opacity: 1, y: 0 }}
              viewport={{ once: true, amount: 0.3 }}
              transition={{ duration: 0.25, delay: i * 0.06 }}
              className="rounded-lg border border-slate-200 bg-white p-5"
            >
              <div className="h-1 w-8 rounded bg-[#2F54EB]" />
              <h3 className="mt-3 font-semibold">{s.title}</h3>
              <p className="mt-1 text-sm text-slate-600">{s.desc}</p>
            </motion.div>
          ))}
        </div>
      </section>
    </div>
  );
}
