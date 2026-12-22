// [EN] Editor workspace: audits text, jumps to findings and keeps voice exceptions on this device.
// [PT] Área de edição: analisa o texto, localiza achados e guarda exceções de voz neste aparelho.
"use client";
import { useEffect, useState } from "react";
import { EditorContent, useEditor } from "@tiptap/react";
import StarterKit from "@tiptap/starter-kit";

type Finding = { rule_id: string; name: string; severity: "high" | "medium" | "low"; block_id: string; matched_text: string; start: number; end: number; explanation: string };
type Exception = { rule_id: string; phrase: string };
const API = process.env.NEXT_PUBLIC_API_URL ?? "http://localhost:8000";
const TONE = { high: "border-high text-high", medium: "border-medium text-medium border-dashed", low: "border-low text-low border-dotted" };

// [EN] The single workspace screen.
// [PT] A tela única de trabalho.
export default function Page() {
  const editor = useEditor({ extensions: [StarterKit], immediatelyRender: false, editorProps: { attributes: { "aria-label": "Your document" } } });
  const [language, setLanguage] = useState("en");
  const [type, setType] = useState("personal");
  const [baseline, setBaseline] = useState("");
  const [findings, setFindings] = useState<Finding[] | null>(null);
  const [exceptions, setExceptions] = useState<Exception[]>([]);
  const [size, setSize] = useState("1rem");
  const [status, setStatus] = useState("");

  useEffect(() => {
    try { setExceptions(JSON.parse(localStorage.getItem("voice") ?? "[]")); } catch {}
  }, []);

  // [EN] Sends each text block with its editor position so offsets stay aligned.
  // [PT] Envia cada bloco com sua posição no editor para manter os deslocamentos alinhados.
  async function analyze(allowed = exceptions) {
    if (!editor) return;
    const blocks: { block_id: string; text: string }[] = [];
    editor.state.doc.descendants((node, position) => {
      if (!node.isTextblock) return true;
      blocks.push({ block_id: String(position), text: node.textBetween(0, node.content.size, "", "\n") });
      return false;
    });
    setStatus("Analyzing…");
    try {
      const response = await fetch(`${API}/api/guest/analyze`, { method: "POST", headers: { "Content-Type": "application/json" }, body: JSON.stringify({ language, document_type: type, blocks, baseline, exceptions: allowed }) });
      if (!response.ok) throw new Error();
      setFindings((await response.json()).findings);
      setStatus("");
    } catch {
      setStatus("Analysis failed. Check that the API is running and the text is within limits.");
    }
  }

  // [EN] "Don't Flag My Voice": remembers the phrase and scans again.
  // [PT] "Não sinalize minha voz": memoriza a expressão e analisa de novo.
  function keepVoice(finding: Finding) {
    const next = [...exceptions, { rule_id: finding.rule_id, phrase: finding.matched_text }];
    setExceptions(next);
    localStorage.setItem("voice", JSON.stringify(next));
    analyze(next);
  }

  // [EN] Downloads a local disclosure record; nothing is uploaded.
  // [PT] Baixa um registro de transparência local; nada é enviado.
  function exportAudit() {
    const record = { exported_at: new Date().toISOString(), text: editor?.getText(), findings, exceptions };
    const link = document.createElement("a");
    link.href = URL.createObjectURL(new Blob([JSON.stringify(record, null, 2)], { type: "application/json" }));
    link.download = "audit-trail.json";
    link.click();
    URL.revokeObjectURL(link.href);
  }

  const field = "rounded border border-line bg-sheet p-2";
  return (
    <main className="mx-auto grid max-w-6xl gap-6 p-6 lg:grid-cols-[1fr_22rem]" style={{ fontSize: size }}>
      <section>
        <p aria-hidden className="text-3xl font-bold text-sage">Not A.I., A.utism</p>
        <h1 className="mb-4">Not AI, Autism: a writing auditor that keeps your voice</h1>
        <div className="mb-3 flex flex-wrap gap-2">
          <select aria-label="Document language" className={field} value={language} onChange={(e) => { setLanguage(e.target.value); setFindings(null); }}>
            <option value="en">English</option><option value="pt-BR">Português (Brasil)</option>
          </select>
          <select aria-label="Document type" className={field} value={type} onChange={(e) => setType(e.target.value)}>
            {["personal", "academic", "professional", "conversational", "creative", "technical", "encyclopedic"].map((t) => <option key={t}>{t}</option>)}
          </select>
          <select aria-label="Text size" className={field} value={size} onChange={(e) => setSize(e.target.value)}>
            <option value="1rem">Regular text</option><option value="1.2rem">Larger text</option>
          </select>
        </div>
        <details className="mb-3">
          <summary>Add a sample of your own writing (optional)</summary>
          <textarea aria-label="Writing sample" className={`${field} mt-2 w-full`} rows={4} value={baseline} onChange={(e) => setBaseline(e.target.value)} />
        </details>
        <div className="rounded-lg border border-line bg-sheet"><EditorContent editor={editor} /></div>
        <button className="mt-3 mr-2 rounded bg-sage px-4 py-2 text-white" onClick={() => analyze()}>Analyze text</button>
        {findings && <button className={field} onClick={exportAudit}>Export audit trail</button>}
      </section>
      <aside aria-live="polite">
        <p role="status">{status || (findings ? `${findings.length} findings` : "Paste or type your text, then analyze it.")}</p>
        {findings?.map((f, i) => (
          <article key={i} className={`mt-3 border-l-4 bg-sheet p-3 ${TONE[f.severity]}`}>
            <h2 className="font-bold">{f.severity} priority: {f.name} ({f.rule_id})</h2>
            <blockquote className="my-2 text-ink">“{f.matched_text}”</blockquote>
            <p className="text-ink">{f.explanation}</p>
            <button className="mr-3 underline" onClick={() => editor?.chain().focus().setTextSelection({ from: +f.block_id + 1 + f.start, to: +f.block_id + 1 + f.end }).run()}>Show in text</button>
            <button className="underline" onClick={() => keepVoice(f)}>Don’t flag my voice</button>
          </article>
        ))}
      </aside>
    </main>
  );
}
