import React from "react";
import ReactDOM from "react-dom/client";
import { QueryClient, QueryClientProvider } from "@tanstack/react-query";
import { AuthProvider } from "./api/auth";
import { App } from "./App";
import "@fontsource-variable/inter";
import "./index.css";
const theme = localStorage.getItem("clinic-theme") || "system";
document.documentElement.dataset.theme =
  theme === "system"
    ? matchMedia("(prefers-color-scheme: dark)").matches
      ? "dark"
      : "light"
    : theme;
matchMedia("(prefers-color-scheme: dark)").addEventListener(
  "change",
  (event) => {
    if ((localStorage.getItem("clinic-theme") || "system") === "system")
      document.documentElement.dataset.theme = event.matches ? "dark" : "light";
  },
);
const client = new QueryClient({
  defaultOptions: { queries: { retry: 1, refetchOnWindowFocus: false } },
});
ReactDOM.createRoot(document.getElementById("root")!).render(
  <React.StrictMode>
    <QueryClientProvider client={client}>
      <AuthProvider>
        <App />
      </AuthProvider>
    </QueryClientProvider>
  </React.StrictMode>,
);
if (import.meta.env.PROD && "serviceWorker" in navigator)
  navigator.serviceWorker.register("/sw.js").catch(() => {});
