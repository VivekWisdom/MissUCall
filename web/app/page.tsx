import app from "../../app.config.json";

export default function Home() {
  return (
    <main className="mx-auto flex w-full max-w-md flex-1 flex-col justify-center gap-3 px-6">
      <h1 className="text-4xl font-semibold">{app.name}</h1>
      <p className="text-xl">{app.tagline}</p>
    </main>
  );
}
