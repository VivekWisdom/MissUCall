import { ApiError } from "@/lib/api";
import { secondary } from "@/lib/ui";
import { Welcome } from "./welcome";

type Props = { error: ApiError | true; onRetry: () => void };

/** Why a page has nothing to show. A new visitor has no space yet, so they are welcomed. */
export function LoadFailed({ error, onRetry }: Props) {
  if (error instanceof ApiError && error.status === 401) return <Welcome onOpen={onRetry} />;
  return (
    <div className="flex flex-1 flex-col justify-center gap-4">
      <p className="text-xl">This page couldn’t load. Try again in a moment.</p>
      <button type="button" onClick={onRetry} className={secondary}>
        Try again
      </button>
    </div>
  );
}
