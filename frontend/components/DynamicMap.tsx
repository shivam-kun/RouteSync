"use client";

import dynamic from "next/dynamic";

/**
 * Dynamically import the Map component with SSR disabled.
 * Leaflet depends on `window` which is unavailable during server rendering.
 */
const DynamicMap = dynamic(() => import("./Map"), {
  ssr: false,
  loading: () => (
    <div
      style={{
        height: "100%",
        width: "100%",
        display: "flex",
        alignItems: "center",
        justifyContent: "center",
        background: "#1e1e2e",
        borderRadius: "0.75rem",
        color: "#a1a1aa",
      }}
    >
      Loading map…
    </div>
  ),
});

export default DynamicMap;
export type { RoutePoint } from "./Map";
