import { createRoot } from 'react-dom/client';
import { BrowserRouter } from 'react-router-dom';
import App from './App';
import './styles/tokens.css';
import './styles/app.css';
import './styles/v2.css';

// Note: StrictMode is intentionally omitted. Its dev-only double-invoke of
// effects would open the SSE stream twice on a cold load and trigger a second
// (credit-costing) pipeline run. Production builds don't double-invoke.
createRoot(document.getElementById('root')!).render(
  <BrowserRouter>
    <App />
  </BrowserRouter>,
);
