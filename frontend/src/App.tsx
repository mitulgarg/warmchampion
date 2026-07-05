import { useEffect, useRef, useState } from 'react';
import { NavLink, Route, Routes, useNavigate } from 'react-router-dom';
import { PipelineLoader } from './components/PipelineLoader';
import { useDigest } from './hooks/useDigest';
import { useRuns } from './hooks/useRuns';
import { useWatchlists } from './hooks/useWatchlists';
import { ActivityPage } from './pages/ActivityPage';
import { BriefingPage } from './pages/BriefingPage';
import { RunsPage } from './pages/RunsPage';

export default function App() {
  const { digest, loading, error, progress, liveLogs, runNew, cancel, viewRun } = useDigest();
  const { runs, reload } = useRuns();
  const watchlists = useWatchlists();
  const navigate = useNavigate();

  // '' = let the backend pick the mode default; otherwise a specific watchlist key.
  const [watchlistKey, setWatchlistKey] = useState('');

  // On first load, show the latest saved run if one exists — no pipeline, no
  // credits. If there is no history, the empty state prompts a manual run.
  const bootedRef = useRef(false);
  useEffect(() => {
    if (bootedRef.current || runs.length === 0) return;
    bootedRef.current = true;
    void viewRun(runs[0].id);
  }, [runs, viewRun]);

  const handleNewRun = () => runNew(watchlistKey || undefined, () => void reload());
  const handleViewRun = (id: string) => {
    void viewRun(id);
    navigate('/');
  };

  const activeSeq = digest ? runs.find((r) => r.generated_at === digest.generated_at)?.seq : undefined;
  const generatedAt = digest ? new Date(digest.generated_at).toLocaleString() : null;

  return (
    <div className="app">
      <header className="masthead">
        <div className="masthead__brand">
          <span className="masthead__mark" aria-hidden="true">◆</span>
          <div>
            <h1 className="masthead__title">Warm Path</h1>
            <p className="masthead__tagline">Champion-move intelligence · daily briefing</p>
          </div>
        </div>

        <nav className="nav" aria-label="Views">
          <NavLink to="/" end className={({ isActive }) => `nav__link${isActive ? ' nav__link--active' : ''}`}>
            Briefing
          </NavLink>
          <NavLink to="/activity" className={({ isActive }) => `nav__link${isActive ? ' nav__link--active' : ''}`}>
            Activity
          </NavLink>
          <NavLink to="/runs" className={({ isActive }) => `nav__link${isActive ? ' nav__link--active' : ''}`}>
            Runs
          </NavLink>
        </nav>

        <div className="masthead__meta">
          <label className="watchlist-select" title="Champion watchlist to run">
            <span className="watchlist-select__label">Watchlist</span>
            <select value={watchlistKey} onChange={(e) => setWatchlistKey(e.target.value)} disabled={loading}>
              <option value="">Auto</option>
              {watchlists.map((w) => (
                <option key={w.key} value={w.key}>
                  {w.label} ({w.count})
                </option>
              ))}
            </select>
          </label>
          <button className="refresh" onClick={handleNewRun} disabled={loading}>
            {loading ? 'Running…' : '+ New run'}
          </button>
        </div>
      </header>

      {digest && (
        <div className="statsbar">
          {activeSeq != null && <span className="statsbar__run">Run {activeSeq}</span>}
          {digest.watchlist && <span className="statsbar__wl">{digest.watchlist.label}</span>}
          <span><strong>{digest.stats.tracked}</strong> tracked</span>
          <span><strong>{digest.stats.moves}</strong> moves detected</span>
          <span><strong>{digest.stats.surfaced}</strong> surfaced · top {digest.surface_top_n}</span>
          {generatedAt && <span className="statsbar__time">{generatedAt}</span>}
        </div>
      )}

      <main className="feed">
        {error && <p className="state state--error">Couldn’t load: {error}</p>}
        {!digest && !loading && !error && (
          <div className="empty">
            <h2 className="empty__title">No runs yet</h2>
            <p className="empty__sub">Execute the pipeline to detect champion moves and build your first briefing.</p>
            <button className="refresh" onClick={handleNewRun}>Run the pipeline</button>
          </div>
        )}
        <Routes>
          <Route path="/" element={digest ? <BriefingPage digest={digest} /> : null} />
          <Route path="/activity" element={digest ? <ActivityPage digest={digest} /> : null} />
          <Route
            path="/runs"
            element={
              <RunsPage
                runs={runs}
                activeGeneratedAt={digest?.generated_at ?? null}
                onView={handleViewRun}
                onNew={handleNewRun}
              />
            }
          />
        </Routes>
      </main>

      <footer className="colophon">
        <p>
          One event, two actions. The score is computed deterministically in code; the trigger is a
          person-enrich diff against last-known employer (the production trigger is Watcher). The board
          surfaces the top {digest?.surface_top_n ?? 8} of {digest?.stats.tracked ?? 0} tracked champions.
        </p>
      </footer>

      {loading && <PipelineLoader progress={progress} logs={liveLogs} onCancel={cancel} />}
    </div>
  );
}
