// Sentry first, so errors while the app loads are caught too.
import { Sentry } from "@/sentry";
import React from "react";
import ReactDOM from "react-dom/client";
import "@fontsource-variable/bricolage-grotesque/wght.css";
import "@fontsource-variable/instrument-sans/index.css";
import "@/index.css";
import "@/theme.css";
import "@/dashboard.css";
import "@/login.css";
import "@/motion.css";
import App from "@/App";

// React 19 error hooks report render errors to Sentry (a no-op while Sentry is off).
const root = ReactDOM.createRoot(document.getElementById("root"), {
  onUncaughtError: Sentry.reactErrorHandler(),
  onCaughtError: Sentry.reactErrorHandler(),
  onRecoverableError: Sentry.reactErrorHandler(),
});
root.render(
  <React.StrictMode>
    <App />
  </React.StrictMode>,
);
