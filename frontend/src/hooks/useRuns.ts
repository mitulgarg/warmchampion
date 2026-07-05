import { useCallback, useEffect, useState } from 'react';
import type { RunMeta } from '../types';

interface UseRuns {
  runs: RunMeta[];
  reload: () => Promise<void>;
}

/** Loads the saved run history (metadata only). */
export function useRuns(): UseRuns {
  const [runs, setRuns] = useState<RunMeta[]>([]);

  const reload = useCallback(async () => {
    const res = await fetch('/api/runs');
    if (res.ok) setRuns((await res.json()) as RunMeta[]);
  }, []);

  useEffect(() => {
    reload();
  }, [reload]);

  return { runs, reload };
}