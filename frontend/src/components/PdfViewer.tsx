import { useState } from "react";
import { Document, Page, pdfjs } from "react-pdf";
import { CitationItem } from "../lib/api";

pdfjs.GlobalWorkerOptions.workerSrc = `//unpkg.com/pdfjs-dist@${pdfjs.version}/build/pdf.worker.min.mjs`;

export function PdfViewer({
  fileUrl,
  citation,
  token,
  isDemo,
}: {
  fileUrl: string | null;
  citation: CitationItem | null;
  token: string | null;
  isDemo: boolean;
}) {
  const [numPages, setNumPages] = useState<number>(1);
  const targetPage = citation?.page || 1;

  if (!fileUrl) {
    return (
      <div className="flex h-full items-center justify-center p-6 text-center text-sm text-slate-500">
        Click any citation chip or select a document to inspect the supporting page.
      </div>
    );
  }

  return (
    <div className="flex h-full flex-col">
      <div className="border-b border-slate-200 px-4 py-2.5 text-xs font-semibold dark:border-slate-700">
        {citation ? `${citation.doc_name} — Page ${targetPage} of ${numPages}` : "Document Preview"}
      </div>

      {citation?.passage && (
        <div className="border-b border-slate-200 bg-desk-evidence/40 px-4 py-2 text-xs dark:border-slate-700">
          <span className="font-semibold">Highlighted evidence: </span>
          <span className="font-serif">{citation.passage}...</span>
        </div>
      )}

      <div className="flex-1 overflow-auto p-4">
        <Document
          file={
            {
              url: fileUrl,
              httpHeaders:
                isDemo || !token ? { "X-Demo-Mode": "true" } : { Authorization: `Bearer ${token}` },
            } as any
          }
          onLoadSuccess={({ numPages: n }) => setNumPages(n)}
          loading={<p className="text-xs text-slate-500">Loading PDF...</p>}
          error={<p className="text-xs text-desk-refuse">Could not load PDF preview.</p>}
        >
          <Page pageNumber={Math.min(targetPage, numPages)} width={360} renderTextLayer={false} renderAnnotationLayer={false} />
        </Document>
      </div>
    </div>
  );
}
