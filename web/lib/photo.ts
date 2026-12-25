const LONGEST_SIDE = 2200; // pixels: enough for small handwriting, and well under 4 MB

/**
 * A smaller JPEG of a photo. iPhones save HEIC, which only the browser there can open. Drawing it
 * again also drops what the camera hid in the file, such as the place it was taken.
 */
export async function smaller(photo: Blob): Promise<Blob> {
  const picture = await createImageBitmap(photo);
  const scale = Math.min(1, LONGEST_SIDE / Math.max(picture.width, picture.height));
  const canvas = document.createElement("canvas");
  canvas.width = Math.round(picture.width * scale);
  canvas.height = Math.round(picture.height * scale);
  const pen = canvas.getContext("2d");
  if (!pen) throw new Error("No canvas");
  pen.fillStyle = "white"; // JPEG has no transparency
  pen.fillRect(0, 0, canvas.width, canvas.height);
  pen.drawImage(picture, 0, 0, canvas.width, canvas.height);
  picture.close();
  return new Promise((done, fail) =>
    canvas.toBlob((made) => (made ? done(made) : fail(new Error("No JPEG"))), "image/jpeg", 0.85),
  );
}
