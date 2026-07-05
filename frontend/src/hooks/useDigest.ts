import { useCallback, useEffect, useRef, useState } from 'react';
import type { Digest, LogEntry } from '../types';

export interface Progress {
  done: number;
  total: number;
  champion?: string;
  phase?: string;
}

interface UseDigest {
  digest: Digest | null;
  loading: boolean;
  error: string | null;
  progress: Progress | null;
  liveLogs: LogEntry[];
  /** Run the pipeline now (spends credits) on the given watchlist. Streams
   *  logs/progress; onDone fires on completion. */
  runNew: (watchlistKey?: string, onDone?: () => void) => void;
  /** Abort a run in progress. No result fires, so nothing is saved. */
  cancel: () => void;
  /** Load a saved run by id (no pipeline, no credits). */
  viewRun: (id: string) => Promise<void>;
}

/**
 * Owns the active digest. `viewRun` loads a saved run from history (free);
 * `runNew` executes the pipeline via SSE, streaming live logs + progress.
 */
export function useDigest(): UseDigest {
  const [digest, setDigest] = useState<Digest | null>(null);
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const [progress, setProgress] = useState<Progress | null>(null);
  const [liveLogs, setLiveLogs] = useState<LogEntry[]>([]);

  const esRef = useRef<EventSource | null>(null);
  const finishedRef = useRef(false);

  const viewRun = useCallback(async (id: string) => {
    setError(null);
    const res = await fetch(`/api/runs/${id}`);
    if (res.ok) setDigest((await res.json()) as Digest);
    else setError(`Couldn’t load run ${id} (${res.status})`);
  }, []);

  const runNew = useCallback((watchlistKey?: string, onDone?: () => void) => {
    esRef.current?.close();
    finishedRef.current = false;
    setLoading(true);
    setError(null);
    setLiveLogs([]);
    setProgress(null);

    const qs = watchlistKey ? `?watchlist=${encodeURIComponent(watchlistKey)}` : '';
    const es = new EventSource(`/api/stream${qs}`);
    esRef.current = es;

    es.onmessage = (e) => {
      const ev = JSON.parse(e.data);
      switch (ev.type) {
        case 'log':
          setLiveLogs((prev) => [...prev, ev.log as LogEntry]);
          break;
        case 'progress':
          setProgress({ done: ev.done, total: ev.total, champion: ev.champion, phase: ev.phase });
          break;
        case 'result':
          finishedRef.current = true;
          setDigest(ev.digest as Digest);
          setLoading(false);
          es.close();
          onDone?.();
          break;
        case 'error':
          finishedRef.current = true;
          setError(ev.message ?? 'pipeline error');
          setLoading(false);
          es.close();
          break;
      }
    };

    es.onerror = () => {
      if (!finishedRef.current) {
        setError('stream connection lost');
        setLoading(false);
      }
      es.close();
    };
  }, []);

  const cancel = useCallback(() => {
    finishedRef.current = true; // suppress the onerror handler for a deliberate close
    esRef.current?.close();
    setLoading(false);
    setProgress(null);
  }, []);

  useEffect(() => () => esRef.current?.close(), []);

  return { digest, loading, error, progress, liveLogs, runNew, cancel, viewRun };
}