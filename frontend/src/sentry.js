// Sentry for the EduCentre web app (project noble-dev/educentre-web).
//
// - Off unless REACT_APP_SENTRY_DSN is set at build time. The DSN is not a secret.
// - Environment comes from Vercel's REACT_APP_VERCEL_ENV (production / preview); local
//   builds are "development".
// - Keep data to a minimum: the app holds students' (often minors'), parents' and
//   educators' details. No user info, cookies or request/response bodies are sent, the
//   reset-password token and emails are dropped from URLs, and there is no Session Replay.
import * as Sentry from "@sentry/react";

const dsn = process.env.REACT_APP_SENTRY_DSN || undefined;
const environment = process.env.REACT_APP_VERCEL_ENV || "development";

Sentry.init({
  dsn,
  enabled: Boolean(dsn),
  environment,
  integrations: [Sentry.browserTracingIntegration()],
  // Page loads and navigations; 10% outside local dev, to stay inside the free plan's quota.
  tracesSampleRate: environment === "development" ? 1.0 : 0.1,
  dataCollection: {
    userInfo: false,
    cookies: false,
    httpBodies: [],
    urlQueryParams: { deny: ["token", "email"] },
  },
});

export { Sentry };
