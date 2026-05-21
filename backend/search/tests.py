"""
Unit tests for graphql_builder.build_query.

Verifies that facets are correctly translated into GraphQL where-clause
conditions without hitting any external services.
"""

from django.test import SimpleTestCase
from .schemas import PokemonFacets
from .graphql_builder import build_query


class BuildQueryTypesTest(SimpleTestCase):
    def test_no_facets_returns_bare_query(self):
        facets = PokemonFacets()
        result = build_query(facets)
        self.assertIn("pokemon_v2_pokemon(", result)
        self.assertNotIn("_and", result)

    def test_single_type_filter(self):
        facets = PokemonFacets(types=["fire"])
        result = build_query(facets)
        self.assertIn('"fire"', result)
        self.assertIn("pokemon_v2_pokemontypes", result)

    def test_two_types_produce_two_conditions(self):
        facets = PokemonFacets(types=["fire", "flying"])
        result = build_query(facets)
        self.assertIn('"fire"', result)
        self.assertIn('"flying"', result)

    def test_generation_filter(self):
        facets = PokemonFacets(generation=1)
        result = build_query(facets)
        self.assertIn("generation_id", result)
        self.assertIn("_eq: 1", result)

    def test_legendary_true(self):
        facets = PokemonFacets(is_legendary=True)
        result = build_query(facets)
        self.assertIn("is_legendary", result)
        self.assertIn("_eq: true", result)

    def test_legendary_false(self):
        facets = PokemonFacets(is_legendary=False)
        result = build_query(facets)
        self.assertIn("is_legendary", result)
        self.assertIn("_eq: false", result)

    def test_height_converted_to_decimeters(self):
        # 2.0 m -> 20 dm
        facets = PokemonFacets(min_height_m=2.0)
        result = build_query(facets)
        self.assertIn("height", result)
        self.assertIn("_gte: 20", result)

    def test_weight_converted_to_hectograms(self):
        # 100 kg -> 1000 hg
        facets = PokemonFacets(min_weight_kg=100.0)
        result = build_query(facets)
        self.assertIn("weight", result)
        self.assertIn("_gte: 1000", result)

    def test_name_contains_uses_ilike(self):
        facets = PokemonFacets(name_contains="saur")
        result = build_query(facets)
        self.assertIn("_ilike", result)
        self.assertIn("%saur%", result)

    def test_ability_filter(self):
        facets = PokemonFacets(abilities=["levitate"])
        result = build_query(facets)
        self.assertIn("pokemon_v2_pokemonabilities", result)
        self.assertIn('"levitate"', result)

    def test_stat_filter_increases_fetch_limit(self):
        # When stat filters are active the query should fetch more rows
        facets = PokemonFacets(min_base_stat_total=500, limit=10)
        result = build_query(facets)
        # Default limit is 10, overfetch should be 50 (10*5)
        self.assertIn("limit: 50", result)

    def test_no_stat_filter_respects_limit(self):
        facets = PokemonFacets(limit=15)
        result = build_query(facets)
        self.assertIn("limit: 15", result)

    def test_query_includes_all_response_fields(self):
        facets = PokemonFacets()
        result = build_query(facets)
        for field in ["id", "name", "height", "weight",
                      "pokemon_v2_pokemontypes", "pokemon_v2_pokemonsprites",
                      "pokemon_v2_pokemonstats", "pokemon_v2_pokemonspecy"]:
            self.assertIn(field, result)

    def test_name_contains_sanitizes_percent(self):
        facets = PokemonFacets(name_contains="sa%ur")
        result = build_query(facets)
        self.assertNotIn("sa%ur", result)
        self.assertIn("saur", result)

    def test_name_contains_sanitizes_backslash(self):
        facets = PokemonFacets(name_contains="sa\\ur")
        result = build_query(facets)
        self.assertNotIn("\\", result)

    def test_ability_sanitizes_backslash(self):
        facets = PokemonFacets(abilities=["lev\\itate"])
        result = build_query(facets)
        self.assertNotIn("\\", result)


class SchemaBoundsTest(SimpleTestCase):
    """Out-of-range numeric facets must be rejected before they reach the builder."""

    def test_infinite_height_is_rejected(self):
        from pydantic import ValidationError
        with self.assertRaises(ValidationError):
            PokemonFacets(min_height_m=float("inf"))

    def test_nan_weight_is_rejected(self):
        from pydantic import ValidationError
        with self.assertRaises(ValidationError):
            PokemonFacets(max_weight_kg=float("nan"))

    def test_negative_height_is_rejected(self):
        from pydantic import ValidationError
        with self.assertRaises(ValidationError):
            PokemonFacets(min_height_m=-1.0)


class SearchViewErrorPathsTest(SimpleTestCase):
    """Error paths that never reach the LLM or PokeAPI."""

    def test_invalid_json_returns_400(self):
        resp = self.client.post(
            "/api/search", data="not json", content_type="application/json"
        )
        self.assertEqual(resp.status_code, 400)

    def test_empty_query_returns_400(self):
        resp = self.client.post(
            "/api/search", data={"query": ""}, content_type="application/json"
        )
        self.assertEqual(resp.status_code, 400)

    def test_missing_query_returns_400(self):
        resp = self.client.post(
            "/api/search", data={}, content_type="application/json"
        )
        self.assertEqual(resp.status_code, 400)

    def test_get_method_not_allowed(self):
        resp = self.client.get("/api/search")
        self.assertEqual(resp.status_code, 405)
