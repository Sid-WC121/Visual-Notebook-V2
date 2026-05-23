import { QueryClient, QueryClientProvider } from "@tanstack/react-query";
import React from "react";
import ReactDOM from "react-dom/client";
import App from "@/App";
// Leaflet base styles — needed so its tiles, controls, and marker icons
// render at the right size/position. Without this the map shows broken
// tiles and points are placed off-screen.
import "leaflet/dist/leaflet.css";
import "./global.css";
import { TooltipProvider } from "@/components/ui/Tooltip";

const qc = new QueryClient({
  defaultOptions: {
    queries: {
      retry: false,
      refetchOnWindowFocus: false,
    },
  },
});

ReactDOM.createRoot(document.getElementById("root")!).render(
  <React.StrictMode>
    <QueryClientProvider client={qc}>
      <TooltipProvider delayDuration={400}>
        <App />
      </TooltipProvider>
    </QueryClientProvider>
  </React.StrictMode>,
);
