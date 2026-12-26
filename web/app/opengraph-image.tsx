import { readFile } from "node:fs/promises";
import path from "node:path";
import { ImageResponse } from "next/og";
import app from "../../app.config.json";

export const alt = `${app.name}, with a thread hanging from one o to the other. ${app.tagline}`;
export const size = { width: 1200, height: 630 };
export const contentType = "image/png";

const asset = (name: string) => path.join(process.cwd(), "assets", name);
const font = await readFile(asset("mukta-semibold-latin.ttf"));
const logo = `data:image/svg+xml;base64,${await readFile(asset("wordmark-on-green.svg"), "base64")}`;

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
          justifyContent: "center",
          background: "#1f6b4f",
          color: "#fdf8f1",
          fontFamily: "Mukta",
        }}
      >
        {/* eslint-disable-next-line jsx-a11y/alt-text -- it is drawn into a picture, which has its own */}
        <img src={logo} width={860} height={251} />
        <div style={{ marginTop: 36, fontSize: 60, lineHeight: 1.2 }}>{app.tagline}</div>
      </div>
    ),
    { ...size, fonts: [{ name: "Mukta", data: font, weight: 600, style: "normal" }] },
  );
}
