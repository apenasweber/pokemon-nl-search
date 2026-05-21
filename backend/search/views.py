import json
import logging
import time

import anthropic
import httpx
from django.http import JsonResponse
from django.views.decorators.csrf import csrf_exempt
from django.views.decorators.http import require_POST

logger = logging.getLogger(__name__)


@csrf_exempt
@require_POST
def search(request):
    try:
        body = json.loads(request.body)
    except (json.JSONDecodeError, ValueError):
        return JsonResponse({"error": "Invalid JSON"}, status=400)

    query = body.get("query", "").strip()
    if not query:
        return JsonResponse({"error": "query is required"}, status=400)

    from .extractor import extract_facets
    from .graphql_builder import build_query
    from .pokeapi_client import execute_query, apply_stat_filters

    # Extraction: an upstream LLM failure is a gateway problem (502); anything
    # else (invalid query, bad tool output) is a client-side problem (400).
    t0 = time.monotonic()
    try:
        facets, _meta = extract_facets(query)
    except anthropic.APIError:
        logger.exception("LLM extraction failed (upstream)")
        return JsonResponse({"error": "LLM service unavailable"}, status=502)
    except Exception:
        logger.exception("LLM extraction failed (bad output)")
        return JsonResponse(
            {"error": "Could not extract search facets from the query"},
            status=400,
        )
    extraction_ms = int((time.monotonic() - t0) * 1000)

    try:
        gql = build_query(facets)
    except Exception:
        logger.exception("GraphQL query build failed")
        return JsonResponse({"error": "Internal error building query"}, status=500)

    # PokeAPI fetch: upstream/network failure is a gateway problem (502).
    t1 = time.monotonic()
    try:
        raw_results = execute_query(gql)
    except (httpx.HTTPError, ValueError):
        logger.exception("PokeAPI fetch failed")
        return JsonResponse(
            {"error": "Failed to fetch results from PokeAPI"},
            status=502,
        )
    fetch_ms = int((time.monotonic() - t1) * 1000)

    results = apply_stat_filters(raw_results, facets)

    return JsonResponse({
        "input": query,
        "facets": facets.model_dump(),
        "generated_query": gql,
        "results": results,
        "meta": {
            "extraction_ms": extraction_ms,
            "fetch_ms": fetch_ms,
            "result_count": len(results),
        },
    })
