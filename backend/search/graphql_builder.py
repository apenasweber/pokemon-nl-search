"""
Build PokeAPI GraphQL queries from PokemonFacets.

Height in API: decimeters (1dm = 0.1m)
Weight in API: hectograms (1hg = 0.1kg)
Base stat total: no direct field; fetched per stat and summed in Python.
"""

from .schemas import PokemonFacets


def build_query(facets: PokemonFacets) -> str:
    """Return a GraphQL query string for the given facets."""
    where_parts: list[str] = []

    # Type filters (AND: all requested types must be present)
    for ptype in facets.types:
        where_parts.append(
            f'{{ pokemon_v2_pokemontypes: {{ pokemon_v2_type: {{ name: {{ _eq: "{ptype}" }} }} }} }}'
        )

    # Generation
    if facets.generation is not None:
        where_parts.append(
            f"{{ pokemon_v2_pokemonspecy: {{ generation_id: {{ _eq: {facets.generation} }} }} }}"
        )

    # Legendary / mythical flags
    if facets.is_legendary is not None:
        val = "true" if facets.is_legendary else "false"
        where_parts.append(
            f"{{ pokemon_v2_pokemonspecy: {{ is_legendary: {{ _eq: {val} }} }} }}"
        )
    if facets.is_mythical is not None:
        val = "true" if facets.is_mythical else "false"
        where_parts.append(
            f"{{ pokemon_v2_pokemonspecy: {{ is_mythical: {{ _eq: {val} }} }} }}"
        )

    # Height (meters -> decimeters, multiply by 10)
    if facets.min_height_m is not None:
        dm = int(facets.min_height_m * 10)
        where_parts.append(f"{{ height: {{ _gte: {dm} }} }}")
    if facets.max_height_m is not None:
        dm = int(facets.max_height_m * 10)
        where_parts.append(f"{{ height: {{ _lte: {dm} }} }}")

    # Weight (kg -> hectograms, multiply by 10)
    if facets.min_weight_kg is not None:
        hg = int(facets.min_weight_kg * 10)
        where_parts.append(f"{{ weight: {{ _gte: {hg} }} }}")
    if facets.max_weight_kg is not None:
        hg = int(facets.max_weight_kg * 10)
        where_parts.append(f"{{ weight: {{ _lte: {hg} }} }}")

    # Ability filters (AND: all requested abilities must be present)
    for ability in facets.abilities:
        # Strip backslash and quote: both can break the GraphQL string literal.
        safe = ability.replace("\\", "").replace('"', "")
        where_parts.append(
            f'{{ pokemon_v2_pokemonabilities: {{ pokemon_v2_ability: {{ name: {{ _eq: "{safe}" }} }} }} }}'
        )

    # Name contains (case-insensitive)
    if facets.name_contains is not None:
        safe = facets.name_contains.replace("\\", "").replace('"', "").replace("%", "")
        where_parts.append(f'{{ name: {{ _ilike: "%{safe}%" }} }}')

    # Fetch extra rows when stat filters are active (post-filter in Python)
    fetch_limit = facets.limit
    has_stat_filter = (
        facets.min_base_stat_total is not None or facets.max_base_stat_total is not None
    )
    if has_stat_filter:
        # Overfetch to compensate for Python-side filtering
        fetch_limit = min(facets.limit * 5, 200)

    where_clause = ""
    if where_parts:
        conditions = ", ".join(where_parts)
        where_clause = f"where: {{ _and: [{conditions}] }}, "

    return f"""{{
  pokemon_v2_pokemon({where_clause}limit: {fetch_limit}, order_by: {{id: asc}}) {{
    id
    name
    height
    weight
    pokemon_v2_pokemontypes {{
      pokemon_v2_type {{
        name
      }}
    }}
    pokemon_v2_pokemonsprites {{
      sprites
    }}
    pokemon_v2_pokemonstats {{
      base_stat
      pokemon_v2_stat {{
        name
      }}
    }}
    pokemon_v2_pokemonspecy {{
      is_legendary
      is_mythical
      generation_id
    }}
  }}
}}"""
