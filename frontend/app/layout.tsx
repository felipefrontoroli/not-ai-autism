// [EN] Root layout with search metadata; uses "Not AI, Autism" so search engines index the name cleanly.
// [PT] Layout raiz com metadados de busca; usa "Not AI, Autism" para o nome ser indexado corretamente.
import type { Metadata } from "next";
import "./globals.css";

export const metadata: Metadata = {
  title: "Not AI, Autism | Writing Auditor for Neurodivergent Writers",
  description: "Understand what AI detectors may flag in your writing while keeping your voice.",
};

// [EN] Wraps the page and publishes the WebSite structured data.
// [PT] Envolve a página e publica os dados estruturados WebSite.
export default function RootLayout({ children }: { children: React.ReactNode }) {
  const site = { "@context": "https://schema.org", "@type": "WebSite", name: "Not AI, Autism", url: "https://notaiautism.com" };
  return (
    <html lang="en">
      <body>
        <script type="application/ld+json" dangerouslySetInnerHTML={{ __html: JSON.stringify(site) }} />
        {children}
      </body>
    </html>
  );
}
