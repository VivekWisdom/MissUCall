import path from "node:path";
import type { NextConfig } from "next";

const apiOrigin = process.env.API_ORIGIN ?? "http://127.0.0.1:8000";

const nextConfig: NextConfig = {
  async rewrites() {
    // Without a space there is nothing to show at these addresses but the landing page. The
    // cookie only picks the page: the API decides what anyone may see. On your own computer you
    // are the owner and need no cookie.
    const noSpace = { missing: [{ type: "cookie" as const, key: "space" }], destination: "/welcome" };
    const landing = process.env.LOCAL_OWNER === "1" ? [] : ["/", "/how-it-works"];
    return {
      beforeFiles: landing.map((source) => ({ source, ...noSpace })),
      afterFiles: [{ source: "/api/:path*", destination: `${apiOrigin}/api/:path*` }],
      fallback: [],
    };
  },
  async redirects() {
    // If Supabase doesn't have our exact return address on its list, it sends people to the front
    // page with the code instead.
    return [
      {
        source: "/",
        has: [{ type: "query" as const, key: "code" }],
        destination: "/api/sign-in/back",
        permanent: false,
      },
    ];
  },
  cacheComponents: true,
  partialPrefetching: true,
  turbopack: {
    // The repo root, so the app can import ../app.config.json.
    root: path.join(__dirname, ".."),
    rules: {
      "*.css": {
        loaders: ["@tailwindcss/turbopack"],
        as: "*.css",
      },
    },
  },
};

export default nextConfig;
