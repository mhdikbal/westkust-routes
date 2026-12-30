import type { PolityShard } from './types';

const cache = new Map<string, PolityShard>();

export async function loadPolityShard(slug: string): Promise<PolityShard> {
  const clean = slug.replace(/[^a-z0-9_]/gi, '').toLowerCase();
  if (cache.has(clean)) return cache.get(clean)!;
  const res = await fetch(`./data/shards/${clean}.json`);
  if (!res.ok) {
    throw new Error(`Gagal memuat shard ${clean} (HTTP ${res.status})`);
  }
  const data = (await res.json()) as PolityShard;
  cache.set(clean, data);
  return data;
}
