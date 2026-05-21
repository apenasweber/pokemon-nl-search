import { useState } from 'react';
import type { Facets } from '../types';

interface DebugPanelProps {
  facets: Facets | null;
  generatedQuery: string | null;
}

interface CollapsibleBlockProps {
  title: string;
  content: string;
  language?: string;
}

function CollapsibleBlock({ title, content, language = 'json' }: CollapsibleBlockProps) {
  const [open, setOpen] = useState(true);
  const [copied, setCopied] = useState(false);

  const handleCopy = async () => {
    try {
      await navigator.clipboard.writeText(content);
      setCopied(true);
      setTimeout(() => setCopied(false), 1500);
    } catch {
      // Fallback for environments without clipboard API
      const el = document.createElement('textarea');
      el.value = content;
      document.body.appendChild(el);
      el.select();
      document.execCommand('copy');
      document.body.removeChild(el);
      setCopied(true);
      setTimeout(() => setCopied(false), 1500);
    }
  };

  return (
    <div className="border border-gray-700 rounded-lg overflow-hidden">
      {/* Header */}
      <div className="flex items-center justify-between px-3 py-2 bg-gray-800 border-b border-gray-700">
        <button
          onClick={() => setOpen((v) => !v)}
          className="flex items-center gap-2 text-sm font-semibold text-gray-300 hover:text-white transition-colors"
        >
          <svg
            className={`w-3.5 h-3.5 transition-transform ${open ? 'rotate-90' : ''}`}
            fill="none"
            viewBox="0 0 24 24"
            stroke="currentColor"
            strokeWidth={2}
          >
            <path strokeLinecap="round" strokeLinejoin="round" d="M9 5l7 7-7 7" />
          </svg>
          {title}
        </button>
        <button
          onClick={handleCopy}
          className="text-xs px-2 py-1 rounded bg-gray-700 text-gray-300 hover:bg-gray-600 transition-colors"
        >
          {copied ? 'Copied!' : 'Copy'}
        </button>
      </div>

      {/* Content */}
      {open && (
        <pre className={`p-3 text-xs overflow-x-auto text-gray-300 bg-gray-900 font-mono leading-relaxed language-${language}`}>
          {content}
        </pre>
      )}
    </div>
  );
}

export default function DebugPanel({ facets, generatedQuery }: DebugPanelProps) {
  if (!facets && !generatedQuery) {
    return (
      <aside className="w-full h-full flex flex-col gap-4">
        <h2 className="text-sm font-semibold text-gray-500 uppercase tracking-wider">Debug</h2>
        <p className="text-gray-600 text-sm">Run a search to see debug info.</p>
      </aside>
    );
  }

  return (
    <aside className="w-full flex flex-col gap-4">
      <h2 className="text-sm font-semibold text-gray-500 uppercase tracking-wider">Debug</h2>

      {facets && (
        <CollapsibleBlock
          title="Parsed Facets"
          content={JSON.stringify(facets, null, 2)}
          language="json"
        />
      )}

      {generatedQuery && (
        <CollapsibleBlock
          title="Generated GraphQL"
          content={generatedQuery}
          language="graphql"
        />
      )}
    </aside>
  );
}
