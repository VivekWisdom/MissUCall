import { readFile } from "node:fs/promises";
import path from "node:path";
import { ImageResponse } from "next/og";
import app from "../../app.config.json";

export const alt = `Two cups joined by a string. ${app.name}: ${app.tagline}`;
export const size = { width: 1200, height: 630 };
export const contentType = "image/png";

const font = await readFile(path.join(process.cwd(), "assets/mukta-semibold-latin.ttf"));

export default function Image() {
  return new ImageResponse(
    (
      <div
        style={{
          width: "100%",
          height: "100%",
          display: "flex",
          flexDirection: "column",
          alignItems: "center",
          background: "#fdf8f1",
          color: "#2b211b",
          fontFamily: "Mukta",
        }}
      >
        <svg width="1200" height="630" viewBox="0 0 1200 630" style={{ position: "absolute" }}>
          <g fill="none" strokeWidth="9">
            <path d="M172 130 C268 560 932 560 1028 130" stroke="#b8321f" />
            <path d="M172 130 C268 560 932 560 1028 130" stroke="#f2b134" strokeDasharray="8 20" />
          </g>
          <path d="M55 64 L166 82 Q178 130 166 178 L55 196 Z" fill="#1f6b4f" />
          <ellipse cx="55" cy="130" rx="20" ry="66" fill="#1f6b4f" />
          <ellipse cx="55" cy="130" rx="14" ry="55" fill="#1a1310" />
          <path d="M1145 64 L1034 82 Q1022 130 1034 178 L1145 196 Z" fill="#8a5a34" />
          <ellipse cx="1145" cy="130" rx="20" ry="66" fill="#8a5a34" />
          <ellipse cx="1145" cy="130" rx="14" ry="55" fill="#1a1310" />
        </svg>
        <div style={{ marginTop: 110, width: 660, textAlign: "center", fontSize: 112, lineHeight: 1, letterSpacing: -3, display: "flex", justifyContent: "center" }}>
          {app.tagline}
        </div>
        <div style={{ position: "absolute", bottom: 40, fontSize: 52, color: "#1f6b4f" }}>{app.name}</div>
      </div>
    ),
    { ...size, fonts: [{ name: "Mukta", data: font, weight: 600, style: "normal" }] },
  );
}
