"""
PokeAPI GraphQL client.

Executes queries against https://beta.pokeapi.co/graphql/v1beta and
normalizes results into the response shape expected by the frontend.
"""

import json
import httpx
from .schemas import PokemonFacets

POKEAPI_URL = "https://beta.pokeapi.co/graphql/v1beta"
REQUEST_TIMEOUT = 20.0


def execute_query(gql: str) -> list[dict]:
    """Send the GraphQL query and return raw normalized pokemon list."""
    with httpx.Client(timeout=REQUEST_TIMEOUT) as client:
        response = client.post(
            POKEAPI_URL,
            json={"query": gql},
            headers={"Content-Type": "application/json"},
        )
        response.raise_for_status()

    data = response.json()
    if "errors" in data:
        raise ValueError(f"GraphQL error: {data['errors']}")

    raw_list = data.get("data", {}).get("pokemon_v2_pokemon", [])
    return [_normalize(p) for p in raw_list]


def apply_stat_filters(
    results: list[dict], facets: PokemonFacets
) -> list[dict]:
    """Filter by base stat total (Python-side) and trim to requested limit."""
    if facets.min_base_stat_total is None and facets.max_base_stat_total is None:
        return results[: facets.limit]

    filtered = []
    for pokemon in results:
        total = pokemon.get("base_stat_total", 0)
        if facets.min_base_stat_total is not None and total < facets.min_base_stat_total:
            continue
        if facets.max_base_stat_total is not None and total > facets.max_base_stat_total:
            continue
        filtered.append(pokemon)
        if len(filtered) >= facets.limit:
            break

    return filtered


def _normalize(raw: dict) -> dict:
    """Convert a raw PokeAPI pokemon object to the frontend response shape."""
    # Sprite extraction
    sprite_url = None
    sprites_list = raw.get("pokemon_v2_pokemonsprites") or []
    if sprites_list:
        raw_sprites = sprites_list[0].get("sprites")
        if isinstance(raw_sprites, str):
            try:
                raw_sprites = json.loads(raw_sprites)
            except (json.JSONDecodeError, TypeError):
                raw_sprites = {}
        if isinstance(raw_sprites, dict):
            sprite_url = (
                raw_sprites.get("front_default")
                or raw_sprites.get("other", {})
                .get("official-artwork", {})
                .get("front_default")
            )

    # Types
    types = [
        t["pokemon_v2_type"]["name"]
        for t in (raw.get("pokemon_v2_pokemontypes") or [])
        if t.get("pokemon_v2_type")
    ]

    # Stats
    stats: dict[str, int] = {}
    for stat_entry in raw.get("pokemon_v2_pokemonstats") or []:
        stat_name = (stat_entry.get("pokemon_v2_stat") or {}).get("name", "")
        stats[stat_name] = stat_entry.get("base_stat", 0)
    base_stat_total = sum(stats.values())

    # Species info
    species = raw.get("pokemon_v2_pokemonspecy") or {}

    return {
        "id": raw.get("id"),
        "name": raw.get("name"),
        "sprite": sprite_url,
        "types": types,
        "base_stat_total": base_stat_total,
        "stats": stats,
        "height_m": round((raw.get("height") or 0) / 10, 1),
        "weight_kg": round((raw.get("weight") or 0) / 10, 1),
        "generation": species.get("generation_id"),
        "is_legendary": species.get("is_legendary", False),
        "is_mythical": species.get("is_mythical", False),
    }
