import type { PokemonResult } from '../types';

interface ResultsGridProps {
  results: PokemonResult[];
  loading: boolean;
}

// 18-type color map matching official Pokemon type colors
const TYPE_COLORS: Record<string, string> = {
  normal:   'bg-gray-400 text-gray-900',
  fire:     'bg-orange-500 text-white',
  water:    'bg-blue-500 text-white',
  electric: 'bg-yellow-400 text-gray-900',
  grass:    'bg-green-500 text-white',
  ice:      'bg-cyan-300 text-gray-900',
  fighting: 'bg-red-700 text-white',
  poison:   'bg-purple-600 text-white',
  ground:   'bg-yellow-600 text-white',
  flying:   'bg-indigo-300 text-gray-900',
  psychic:  'bg-pink-500 text-white',
  bug:      'bg-lime-500 text-gray-900',
  rock:     'bg-yellow-700 text-white',
  ghost:    'bg-purple-800 text-white',
  dragon:   'bg-indigo-700 text-white',
  dark:     'bg-gray-700 text-white',
  steel:    'bg-slate-400 text-gray-900',
  fairy:    'bg-pink-300 text-gray-900',
};

function TypeBadge({ type }: { type: string }) {
  const colorClass = TYPE_COLORS[type.toLowerCase()] ?? 'bg-gray-500 text-white';
  return (
    <span className={`inline-block px-2 py-0.5 rounded text-xs font-semibold uppercase tracking-wide ${colorClass}`}>
      {type}
    </span>
  );
}

function PokemonCard({ pokemon }: { pokemon: PokemonResult }) {
  return (
    <div className="bg-gray-800 rounded-xl p-4 flex flex-col items-center gap-2 border border-gray-700 hover:border-blue-500 transition-colors">
      {/* Sprite */}
      <div className="w-24 h-24 flex items-center justify-center bg-gray-700 rounded-lg">
        {pokemon.sprite ? (
          <img
            src={pokemon.sprite}
            alt={pokemon.name}
            className="w-20 h-20 object-contain pixelated"
            loading="lazy"
          />
        ) : (
          <span className="text-gray-500 text-xs">No image</span>
        )}
      </div>

      {/* Name */}
      <p className="text-white font-semibold capitalize text-base">
        #{pokemon.id} {pokemon.name}
      </p>

      {/* Type badges */}
      <div className="flex flex-wrap gap-1 justify-center">
        {pokemon.types.map((t) => (
          <TypeBadge key={t} type={t} />
        ))}
      </div>

      {/* Stats */}
      <div className="w-full mt-1 text-xs text-gray-400 grid grid-cols-3 gap-1 text-center">
        <div>
          <span className="block text-gray-300 font-medium">{pokemon.base_stat_total}</span>
          <span>BST</span>
        </div>
        <div>
          <span className="block text-gray-300 font-medium">{pokemon.height_m}m</span>
          <span>Height</span>
        </div>
        <div>
          <span className="block text-gray-300 font-medium">{pokemon.weight_kg}kg</span>
          <span>Weight</span>
        </div>
      </div>
    </div>
  );
}

export default function ResultsGrid({ results, loading }: ResultsGridProps) {
  if (loading) {
    // Skeleton placeholder cards
    return (
      <div className="grid grid-cols-2 sm:grid-cols-3 lg:grid-cols-4 gap-4">
        {Array.from({ length: 8 }).map((_, i) => (
          <div key={i} className="bg-gray-800 rounded-xl p-4 flex flex-col items-center gap-2 border border-gray-700 animate-pulse">
            <div className="w-24 h-24 bg-gray-700 rounded-lg" />
            <div className="h-4 w-24 bg-gray-700 rounded" />
            <div className="h-4 w-16 bg-gray-700 rounded" />
          </div>
        ))}
      </div>
    );
  }

  if (results.length === 0) {
    return (
      <div className="flex items-center justify-center h-48 text-gray-500 text-lg">
        No pokemon found, try another query
      </div>
    );
  }

  return (
    <div className="grid grid-cols-2 sm:grid-cols-3 lg:grid-cols-4 gap-4">
      {results.map((pokemon) => (
        <PokemonCard key={pokemon.id} pokemon={pokemon} />
      ))}
    </div>
  );
}
