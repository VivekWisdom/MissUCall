/** One kept line as a picture, drawn in the browser. The line never leaves the phone for it. */

export const SIZE = { width: 1080, height: 1350 };
/** A longer line would be too small to read on a card. */
export const LONGEST = 220;
const EDGE = 110;
const TEXT = { top: 390, bottom: 1130, largest: 92, smallest: 44, line: 1.45 };
const BEADS = ["#b8321f", "#e58a3c", "#f2b134", "#1f6b4f", "#f2b134", "#e58a3c", "#b8321f"];

/** The text in lines that fit. A word that is too long alone still gets its own line. */
export function wrap(text: string, width: number, measure: (text: string) => number) {
  return text.split("\n").flatMap((paragraph) => {
    const lines: string[] = [];
    for (const word of paragraph.split(/\s+/).filter(Boolean)) {
      const longer = lines.length ? `${lines[lines.length - 1]} ${word}` : word;
      if (lines.length && measure(longer) <= width) lines[lines.length - 1] = longer;
      else lines.push(word);
    }
    return lines;
  });
}

/** The largest letters with which the whole text fits. */
export function fit(text: string, measure: (text: string, size: number) => number) {
  const width = SIZE.width - 2 * EDGE;
  for (let size = TEXT.largest; ; size -= 4) {
    const lines = wrap(text, width, (part) => measure(part, size));
    const fits =
      lines.length * size * TEXT.line <= TEXT.bottom - TEXT.top &&
      lines.every((line) => measure(line, size) <= width);
    if (fits || size <= TEXT.smallest) return { size, lines };
  }
}

/** `family` is the page's own list of fonts, so that every script has its letters. */
export async function drawCard(text: string, date: string, family: string): Promise<Blob> {
  // A font that no text on the page has used yet isn't loaded, and would come out as another one.
  await document.fonts.load(`600 48px ${family}`, text + date);
  const canvas = document.createElement("canvas");
  canvas.width = SIZE.width;
  canvas.height = SIZE.height;
  const pen = canvas.getContext("2d");
  if (!pen) throw new Error("this browser can't draw");
  const middle = SIZE.width / 2;

  pen.fillStyle = "#fdf8f1";
  pen.fillRect(0, 0, SIZE.width, SIZE.height);

  // The thread from the person's page, with a bead for a few of its days.
  pen.strokeStyle = "#2b211b";
  pen.lineWidth = 5;
  pen.beginPath();
  pen.moveTo(0, 130);
  pen.quadraticCurveTo(middle, 330, SIZE.width, 130);
  pen.stroke();
  BEADS.forEach((colour, i) => {
    const t = (i + 2) / (BEADS.length + 3);
    pen.fillStyle = colour;
    pen.beginPath();
    pen.arc(t * SIZE.width, 130 + 400 * t * (1 - t), 30, 0, 2 * Math.PI);
    pen.fill();
    pen.stroke();
  });

  const font = (size: number) => `600 ${size}px ${family}`;
  const { size, lines } = fit(text, (part, at) => {
    pen.font = font(at);
    return pen.measureText(part).width;
  });
  pen.fillStyle = "#2b211b";
  pen.textAlign = "center";
  pen.textBaseline = "middle";
  pen.font = font(size);
  const step = size * TEXT.line;
  const top = (TEXT.top + TEXT.bottom - step * (lines.length - 1)) / 2;
  lines.forEach((line, i) => pen.fillText(line, middle, top + i * step));

  pen.font = font(40);
  pen.fillStyle = "#6b5d52";
  pen.fillText(date, middle, 1240);

  return new Promise((resolve, reject) =>
    canvas.toBlob((blob) => (blob ? resolve(blob) : reject(new Error("no picture"))), "image/png"),
  );
}
