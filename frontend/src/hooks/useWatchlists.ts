import { useEffect, useState } from 'react';
import type { Watchlist } from '../types';

/** Loads the selectable champion watchlists discovered in the backend's data/ dir. */
export function useWatchlists(): Watchlist[] {
  const [watchlists, setWatchlists] = useState<Watchlist[]>([]);

  useEffect(() => {
    let active = true;
    fetch('/api/watchlists')
      .then((r) => (r.ok ? r.json() : []))
      .then((data) => active && setWatchlists(data as Watchlist[]))
      .catch(() => active && setWatchlists([]));
    return () => {
      active = false;
    };
  }, []);

  return watchlists;
}