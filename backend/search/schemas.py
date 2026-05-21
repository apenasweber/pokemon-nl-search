from typing import Literal, Optional
from pydantic import BaseModel, Field

PokemonType = Literal[
    "normal", "fire", "water", "electric", "grass", "ice", "fighting",
    "poison", "ground", "flying", "psychic", "bug", "rock", "ghost",
    "dragon", "dark", "steel", "fairy",
]


class PokemonFacets(BaseModel):
    types: list[PokemonType] = Field(default_factory=list)
    generation: Optional[int] = Field(None, ge=1, le=9)
    min_base_stat_total: Optional[int] = Field(None, ge=0, le=800)
    max_base_stat_total: Optional[int] = Field(None, ge=0, le=800)
    min_height_m: Optional[float] = Field(None, ge=0, le=100)
    max_height_m: Optional[float] = Field(None, ge=0, le=100)
    min_weight_kg: Optional[float] = Field(None, ge=0, le=10000)
    max_weight_kg: Optional[float] = Field(None, ge=0, le=10000)
    abilities: list[str] = Field(default_factory=list)
    is_legendary: Optional[bool] = None
    is_mythical: Optional[bool] = None
    name_contains: Optional[str] = None
    limit: int = Field(20, ge=1, le=50)
