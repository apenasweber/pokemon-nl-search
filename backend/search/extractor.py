"""
Extract structured PokemonFacets from a natural language query using Claude
tool use with prompt caching on the system prompt.
"""

import anthropic
from django.conf import settings
from .schemas import PokemonFacets

_client: anthropic.Anthropic | None = None


def _get_client() -> anthropic.Anthropic:
    global _client
    if _client is None:
        # Explicit timeout: the SDK default (600s) could pin a Django worker.
        _client = anthropic.Anthropic(
            api_key=settings.ANTHROPIC_API_KEY, timeout=30.0
        )
    return _client


_SYSTEM_PROMPT = """\
You are a Pokemon search facet extractor. Given a natural language query, call the
extract_facets tool with the structured search criteria extracted from the query.

## Valid Pokemon types (exactly 18):
normal, fire, water, electric, grass, ice, fighting, poison, ground, flying,
psychic, bug, rock, ghost, dragon, dark, steel, fairy

## Field rules:
- types: list of 0-2 types (only valid types from the list above)
- generation: integer 1-9 (map gen names: "Kanto"=1, "Johto"=2, "Hoenn"=3,
  "Sinnoh"=4, "Unova"=5, "Kalos"=6, "Alola"=7, "Galar"=8, "Paldea"=9)
- min_base_stat_total / max_base_stat_total: base stat total range (0-800)
- min_height_m / max_height_m: height in meters
- min_weight_kg / max_weight_kg: weight in kilograms
- abilities: list of ability names (lowercase, hyphenated, e.g. "levitate")
- is_legendary: true for legendary pokemon
- is_mythical: true for mythical pokemon
- name_contains: substring to search in pokemon name
- limit: number of results (default 20, max 50)

## Ambiguity rules:
- "strong" or "powerful" -> min_base_stat_total = 500
- "weak" or "low stats" -> max_base_stat_total = 350
- "tiny" or "small" -> max_height_m = 0.5
- "huge" or "giant" or "large" or "big" -> min_height_m = 2.0
- "heavy" -> min_weight_kg = 100
- "light" or "lightweight" -> max_weight_kg = 20
- "legendary" includes both legendary and mythical unless user specifies one
- When user says "legendary", set is_legendary = true
- When user says "mythical", set is_mythical = true

## Few-shot examples:
1. "electric pokemon" -> types=["electric"]
2. "fire pokemon from gen 1" -> types=["fire"], generation=1
3. "strong dragon pokemon" -> types=["dragon"], min_base_stat_total=500
4. "tiny bug pokemon" -> types=["bug"], max_height_m=0.5
5. "legendary psychic type" -> types=["psychic"], is_legendary=true
"""

_TOOL_SCHEMA = {
    "name": "extract_facets",
    "description": "Extract structured Pokemon search facets from a natural language query.",
    "input_schema": {
        "type": "object",
        "properties": {
            "types": {
                "type": "array",
                "items": {
                    "type": "string",
                    "enum": [
                        "normal", "fire", "water", "electric", "grass", "ice",
                        "fighting", "poison", "ground", "flying", "psychic",
                        "bug", "rock", "ghost", "dragon", "dark", "steel", "fairy",
                    ],
                },
                "description": "Pokemon types to filter by (max 2)",
            },
            "generation": {
                "type": "integer",
                "minimum": 1,
                "maximum": 9,
                "description": "Game generation (1=Kanto through 9=Paldea)",
            },
            "min_base_stat_total": {
                "type": "integer",
                "minimum": 0,
                "maximum": 800,
                "description": "Minimum sum of all base stats",
            },
            "max_base_stat_total": {
                "type": "integer",
                "minimum": 0,
                "maximum": 800,
                "description": "Maximum sum of all base stats",
            },
            "min_height_m": {
                "type": "number",
                "minimum": 0,
                "maximum": 100,
                "description": "Minimum height in meters",
            },
            "max_height_m": {
                "type": "number",
                "minimum": 0,
                "maximum": 100,
                "description": "Maximum height in meters",
            },
            "min_weight_kg": {
                "type": "number",
                "minimum": 0,
                "maximum": 10000,
                "description": "Minimum weight in kilograms",
            },
            "max_weight_kg": {
                "type": "number",
                "minimum": 0,
                "maximum": 10000,
                "description": "Maximum weight in kilograms",
            },
            "abilities": {
                "type": "array",
                "items": {"type": "string"},
                "description": "Ability names (lowercase, hyphenated)",
            },
            "is_legendary": {
                "type": "boolean",
                "description": "Filter legendary pokemon",
            },
            "is_mythical": {
                "type": "boolean",
                "description": "Filter mythical pokemon",
            },
            "name_contains": {
                "type": "string",
                "description": "Substring to match in pokemon name",
            },
            "limit": {
                "type": "integer",
                "minimum": 1,
                "maximum": 50,
                "description": "Number of results to return (default 20)",
            },
        },
        "required": [],
    },
}


def extract_facets(query: str) -> tuple[PokemonFacets, dict]:
    """
    Call Claude to extract PokemonFacets from a natural language query.

    Returns (PokemonFacets, raw_tool_input_dict).
    Raises ValueError if Claude does not call the expected tool.
    """
    client = _get_client()

    response = client.messages.create(
        model="claude-sonnet-4-6",
        max_tokens=512,
        system=[
            {
                "type": "text",
                "text": _SYSTEM_PROMPT,
                "cache_control": {"type": "ephemeral"},
            }
        ],
        tools=[_TOOL_SCHEMA],
        tool_choice={"type": "tool", "name": "extract_facets"},
        messages=[{"role": "user", "content": query}],
    )

    # Locate the tool_use block
    tool_input: dict | None = None
    for block in response.content:
        if block.type == "tool_use" and block.name == "extract_facets":
            tool_input = block.input
            break

    if tool_input is None:
        raise ValueError("Claude did not call extract_facets tool")

    facets = PokemonFacets.model_validate(tool_input)
    return facets, tool_input
