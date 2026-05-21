import { useState } from 'react';
import SearchBar from './components/SearchBar';
import ResultsGrid from './components/ResultsGrid';
import DebugPanel from './components/DebugPanel';
import type { SearchResponse } from './types';

const API_URL = import.meta.env.VITE_API_URL ?? 'http://localhost:8000/api/search';

export default function App() {
  const [loading, setLoading] = useState(false);
  const [response, setResponse] = useState<SearchResponse | null>(null);
  const [error, setError] = useState<string | null>(null);

  const handleSearch = async (query: string) => {
    setLoading(true);
    setError(null);
    setResponse(null);

    try {
      const res = await fetch(API_URL, {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({ query }),
      });

      const data = await res.json();

      if (!res.ok) {
        // Backend returned an error response
        setError(data.error ?? `Request failed with status ${res.status}`);
        return;
      }

      setResponse(data as SearchResponse);
    } catch (err) {
      // Network error or backend not running
      setError(
        err instanceof Error
          ? `Network error: ${err.message}`
          : 'Could not connect to the backend. Is it running on port 8000?'
      );
    } finally {
      setLoading(false);
    }
  };

  return (
    <div className="min-h-screen bg-gray-900 text-gray-100">
      <div className="max-w-7xl mx-auto px-4 py-8">
        {/* Header */}
        <header className="mb-8 text-center">
          <h1 className="text-3xl font-bold text-white mb-1">Pokemon Search</h1>
          <p className="text-gray-500 text-sm">Natural language search powered by LLM + PokeAPI</p>
        </header>

        {/* Search bar */}
        <div className="mb-8">
          <SearchBar onSearch={handleSearch} loading={loading} />
        </div>

        {/* Error banner */}
        {error && (
          <div className="mb-6 px-4 py-3 rounded-lg bg-red-900 border border-red-700 text-red-200 text-sm">
            {error}
          </div>
        )}

        {/* Meta row */}
        {response?.meta && (
          <div className="mb-4 text-xs text-gray-500 flex gap-4">
            <span>{response.meta.result_count} results</span>
            <span>extraction: {response.meta.extraction_ms}ms</span>
            <span>fetch: {response.meta.fetch_ms}ms</span>
          </div>
        )}

        {/* Main content: results + debug panel */}
        <div className="flex flex-col lg:flex-row gap-6">
          {/* Results grid (2/3 width on large screens) */}
          <main className="flex-1 lg:w-2/3">
            <ResultsGrid
              results={response?.results ?? []}
              loading={loading}
            />
          </main>

          {/* Debug panel (1/3 width on large screens) */}
          <div className="lg:w-1/3 shrink-0">
            <DebugPanel
              facets={response?.facets ?? null}
              generatedQuery={response?.generated_query ?? null}
            />
          </div>
        </div>
      </div>
    </div>
  );
}
