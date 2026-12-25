import { ApiError } from "@/lib/api";
import { secondary } from "@/lib/ui";
import { useWords } from "./screens";
import { Welcome } from "./welcome";

type Props = { error: ApiError | true; onRetry: () => void };

/** Why a page has nothing to show. A new visitor has no space yet, so they are offered one. */
export function LoadFailed({ error, onRetry }: Props) {
  const t = useWords();
  if (error instanceof ApiError && error.status === 401) return <Welcome />;
  return (
    <div className="flex flex-1 flex-col justify-center gap-4">
      <p className="text-xl">{t.loadFailed}</p>
      <button type="button" onClick={onRetry} className={secondary}>
        {t.tryAgain}
      </button>
    </div>
  );
}
