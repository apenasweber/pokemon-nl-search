# Pokemon Natural Language Search

- A single-page app that takes a plain-language query and turns it into a faceted search over the PokeAPI.
- An LLM extracts structured facets from the text; the facets become a GraphQL query; results render next to a debug panel showing what was extracted.
- Stack: Django + React + Claude (tool use) + PokeAPI GraphQL.

```
Input text ─▶ Extractor (Claude tool use) ─▶ PokemonFacets (Pydantic)
          ─▶ GraphQL builder ─▶ PokeAPI ─▶ Python post-filter ─▶ Render
```

![Demo](docs/demo.gif)

## How to run

Prerequisites: Python 3.11+, Node 20+, an Anthropic API key.

### Backend (Django, port 8000)

```bash
cd backend
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
cp .env.example .env          # then edit .env, see "Env vars"
python manage.py runserver 8000
```

### Frontend (Vite + React, port 5173)

```bash
cd frontend
npm install
npm run dev
```

Open http://localhost:5173.

### Eval

```bash
python evals/run_evals.py     # run with the backend venv active (needs ANTHROPIC_API_KEY)
```

### Env vars

`backend/.env`:

| Var | Required | Notes |
|-----|----------|-------|
| `ANTHROPIC_API_KEY` | yes | Used by the facet extractor. |
| `SECRET_KEY` | only when `DEBUG=False` | Any long random string. |
| `DEBUG` | no | Defaults to `False`. Set `True` for local dev. |

`frontend/.env` (optional): `VITE_API_URL` overrides the backend URL
(defaults to `http://localhost:8000/api/search`).

## Decisions and trade-offs

Format for each: **decision**, why, trade-off accepted, when I would reconsider.

**PokeAPI GraphQL beta instead of REST.**
- Why: the REST API has no faceted query. Filtering by type + generation + species flags would mean downloading large lists and filtering client-side. The GraphQL beta supports `where`, `_eq`, joins across species/types in a single request.
- Trade-off: the beta endpoint has no SLA and can change schema or go down.
- Reconsider if: this were real production, or the beta were retired. Fallback would be a local cache built from the REST API.

**Tool use instead of prompt + `JSON.parse`.**
- Why: the schema is declared once, the SDK constrains the output to it, and the result drops straight into Pydantic. No brittle string parsing, and the same shape drives the LLM contract and server-side validation. Makes the eval trivial.
- Trade-off: tied to the Anthropic SDK; moving to another provider needs a rewrite of the extractor.
- Reconsider if: multi-provider or self-hosted models were a requirement.

**Pydantic `Literal` for the 18 types.**
- Why: the 18 Pokemon types are a closed enum. If the model hallucinates `"psychic-fire"`, validation fails before it ever becomes a query. Numeric facets are bounded with `ge`/`le` for the same reason.
- Trade-off: the `Literal` must be updated if the type set ever changes (it does not).
- Reconsider: never. This is the right pattern for a closed domain.

**No LangChain, no LlamaIndex, no agent framework.**
- Why: extracting six facet groups is one LLM call with one tool. There is no orchestration, no chaining, no branching to manage.
- Trade-off: if this grew into a multi-step agent, that orchestration would have to be built.
- Reconsider if: there were 3+ steps with real branching.

**Base stat total filtered in memory, not in GraphQL.**
- Why: the PokeAPI exposes individual stats but no aggregated stat-total field. Doing the sum as a GraphQL subquery is meaningfully more work. The builder overfetches (capped at `limit * 5`, max 200) and `apply_stat_filters` sums and filters in Python.
- Trade-off: the result cap before filtering makes pagination on stat-filtered queries imprecise.
- Reconsider if: stat-filtered queries degraded in the eval.

**No RAG, no vector DB.**
- Why: the domain is small and closed (≈1000 Pokemon, 18 types, a few hundred abilities). It fits in an enum and a system prompt.
- Trade-off: free-text ability synonyms ("good at status moves") do not resolve.
- Reconsider if: search by move description or flavor text were added.

**Ambiguity and gen-name mapping resolved in the system prompt.**
- Why: vague words ("strong", "tiny", "heavy") and generation names ("Kanto" = 1) are handled by explicit rules plus five few-shot examples in the prompt. The list is small enough that the prompt resolves it well.
- Trade-off: every query spends tokens on those instructions; this does not scale to many languages. Currently the prompt and the rules are English-only.
- Reconsider if: latency or cost became a problem, or multi-language support were needed; then normalize before the LLM call.

**Django without DRF, plain `JsonResponse`.**
- Why: one endpoint, no auth, no CRUD. A serializer/viewset would be ceremony with no payoff. `DATABASES = {}`; the app is stateless.
- Trade-off: if this became a real API with many endpoints, that debt would come due.
- Reconsider if: there were 3+ endpoints with permission logic.

**Frontend in Vite + React, no Next.**
- Why: a simple SPA with no SSR and no routing. The build stays small.
- Trade-off: zero SEO (does not matter here).
- Reconsider if: this became a product with a landing page and multiple routes.

**No result cache, no rate limiting, no retry/backoff.**
- Why: this is a technical test. Adding that infrastructure would hide what matters (the extraction). The system prompt does use prompt caching, which is one line and a real cost win.
- Trade-off: every request pays full LLM + PokeAPI cost; PokeAPI could rate-limit during a live demo; a transient upstream failure surfaces directly as a 502.
- Reconsider if: this went to production, even as an MVP.

## Architecture

Data flow, not component layout:

```
                 POST /api/search { "query": "..." }
                                │
        ┌───────────────────────▼────────────────────────┐
        │ Django view  (search/views.py)                  │
        │                                                 │
        │  1. extract_facets()  Claude tool use ───┐       │
        │       └─ validated by Pydantic ◀─────────┘       │
        │  2. build_query()     facets ─▶ GraphQL string   │
        │  3. execute_query()   POST to PokeAPI GraphQL    │
        │  4. apply_stat_filters() base-stat-total filter  │
        │       in Python (no native API field)            │
        └───────────────────────┬─────────────────────────┘
                                │
     { input, facets, generated_query, results[], meta }
                                │
        ┌───────────────────────▼─────────────────────────┐
        │ React SPA                                        │
        │  ResultsGrid  ─ cards (sprite, types, BST, ...)  │
        │  DebugPanel   ─ parsed facets + generated GraphQL │
        └──────────────────────────────────────────────────┘
```

| Step | Responsibility | File |
|------|----------------|------|
| Extractor | Natural language → `PokemonFacets`, via a forced Claude tool call | `search/extractor.py` |
| Schema | Single source of truth for the facet shape and bounds | `search/schemas.py` |
| GraphQL builder | `PokemonFacets` → PokeAPI GraphQL query string | `search/graphql_builder.py` |
| PokeAPI client | Run the query, normalize results, apply the stat-total filter | `search/pokeapi_client.py` |
| View | The single `POST /api/search` endpoint | `search/views.py` |

## Eval results

`evals/run_evals.py` runs 20 cases against the extractor and compares only the
fields each case asserts. Full output in `evals/last_run.txt`.

```
TOTAL: 20/20 passed
GLOBAL ACCURACY: 100.0%

PER-FIELD ACCURACY
  types                18/18  (100%)
  generation             6/6  (100%)
  min_base_stat_total    2/2  (100%)
  max_base_stat_total    1/1  (100%)
  min_weight_kg          1/1  (100%)
  max_height_m           2/2  (100%)
  is_legendary           3/3  (100%)
  is_mythical            2/2  (100%)
  limit                  1/1  (100%)
```

Coverage by category: single type (3), type combos (2), generation incl. named
generations (3), stat/size adjectives like "strong"/"tiny"/"heavy" (6),
legendary/mythical (3), ambiguous wording with no extractable facets (1),
explicit result limit (1), combined query (1).

Honest reading: 100% here is **not** a production-accuracy claim. The set is
small, curated, and English-only, and the ambiguity cases test exactly the rules
that are written into the system prompt, so the test is somewhat self-confirming.
No cases failed, so there is nothing to explain away, but that is a signal the
set is too easy, not that the extractor is perfect. The honest next step is a
larger set built from real query logs, including Portuguese inputs.

## Known limitations

- **Base stat total is filtered in Python.** No aggregate field in the API; the builder overfetches (capped) and sums in memory, which makes pagination on stat-filtered queries imprecise.
- **Abilities have no fuzzy matching.** "good defender" does not resolve to anything useful; the ability name must match a real slug.
- **No support for moves, evolutions or regions.** Only the six implemented facet groups.
- **English only.** The prompt and the eval set are English. Other languages, including Portuguese, are untested and likely degrade.
- **Latency averaged 2.4s per query** over a 6-query sample (2.0s-3.3s observed): ~1.9s in the LLM extraction, ~0.5s in the PokeAPI fetch. Exact `extraction_ms` and `fetch_ms` are returned per request in `meta`.
- **Cost measured at ~$0.0026 per search** with `claude-sonnet-4-6` once the system prompt is served from cache (~425 input + ~60 output tokens plus a ~1346-token cached prompt). The first call after the 5-minute cache window expires pays the cache write and costs ~$0.0075.
- **No result cache, no rate limiting, no auth, no retries.** Fine for a local demo, not for a public deployment. PokeAPI may rate-limit during a live demo; a transient upstream failure surfaces as a 502.
- **PokeAPI GraphQL beta has no SLA.** Schema or availability can change.

## What I'd add with more time

- Embedding-based ability synonym resolution (top-k over a canonical list, in pgvector) instead of relying on the model to guess exact slugs.
- Streaming results to the UI as they arrive.
- An LRU / Redis cache for PokeAPI responses, keyed by the generated query.
- An eval set ~5x larger, built from real user queries, including Portuguese.
- Support for moves and evolutions (more facet groups).
- Retry with exponential backoff and a circuit breaker in the PokeAPI client.
- Observability: extraction time per category, cost per query, field hit rate, empty-facet rate.
- A/B testing of prompt variants to tune extraction accuracy.
- A name-search fallback when the extracted facets come back empty.

## Brief interpretation note

The brief's example query is Magic: The Gathering (Elf, Green, Rare, mana < 3),
but the target API is the PokeAPI. I read it as a request to map the
faceted-search idea onto Pokemon equivalents: card type → Pokemon **type**,
color/rarity → **generation** and **legendary/mythical** flags, mana cost →
**base stat total / height / weight** ranges, plus **abilities** and a **name**
substring. Worth flagging on the call.

## Stack and versions

Python 3.11+, Django 5.2, Pydantic 2.13, anthropic SDK 0.103, httpx 0.28,
model `claude-sonnet-4-6`. React 19, Vite 8, Tailwind 4, TypeScript 6, Node 20+.

## Tests

```bash
cd backend && python manage.py test search   # unit tests, no network
cd frontend && npm run build                 # type-check + production build
```

Backend tests cover the GraphQL builder (translation, unit conversions, input
sanitization), schema bounds, and the view error paths (400 / 405). Tests that
would hit the LLM or PokeAPI are intentionally left out of the unit suite; that
path is covered by `evals/` and manual checks.
