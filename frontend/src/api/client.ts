import axios from "axios";

// `withCredentials: true` lets the session cookie ride along on every
// request. The backend sets it on first response; the browser stores
// and replays it. Vite proxies `/api/*` so no CORS host issues.
export const http = axios.create({
  baseURL: "/api",
  withCredentials: true,
  timeout: 30_000,
});

http.interceptors.response.use(
  (r) => r,
  (err) => {
    // Funnel API errors into a single "detail" string when present.
    const detail = err?.response?.data?.detail;
    if (typeof detail === "string") {
      err.message = detail;
    }
    return Promise.reject(err);
  }
);
