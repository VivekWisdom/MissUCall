import type { MetadataRoute } from "next";
import app from "../../app.config.json";

/** Lets people add the app to their Home Screen. iPhones show notifications only from there. */
export default function manifest(): MetadataRoute.Manifest {
  return {
    id: "/",
    name: app.name,
    short_name: app.name,
    description: app.tagline,
    start_url: "/",
    display: "standalone",
    background_color: "#fdf8f1",
    theme_color: "#fdf8f1",
    // Count v up when the drawing changes, or browsers keep the old one.
    icons: [
      { src: "/icon-192.png?v=2", sizes: "192x192", type: "image/png" },
      { src: "/icon-512.png?v=2", sizes: "512x512", type: "image/png" },
      { src: "/icon-maskable-512.png?v=2", sizes: "512x512", type: "image/png", purpose: "maskable" },
    ],
  };
}
