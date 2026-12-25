import { secondary } from "@/lib/ui";

export function LoadFailed({ onRetry }: { onRetry: () => void }) {
  return (
    <div className="flex flex-1 flex-col justify-center gap-4">
      <p className="text-xl">This page couldn’t load. Check that the API is running.</p>
      <button type="button" onClick={onRetry} className={secondary}>
        Try again
      </button>
    </div>
  );
}
