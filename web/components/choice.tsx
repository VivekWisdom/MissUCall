import { field, label } from "@/lib/ui";
import { useWords } from "./screens";

type Props = {
  name: string;
  value: string;
  onChange: (value: string) => void;
  /** The options. Nothing is chosen until they choose. */
  children: React.ReactNode;
};

export function Choice({ name, value, onChange, children }: Props) {
  const t = useWords().personForm;
  return (
    <label className="flex flex-col gap-2">
      <span className={label}>{name}</span>
      <select
        required
        value={value}
        onChange={(event) => onChange(event.target.value)}
        className={field}
      >
        <option value="" disabled>
          {t.choose}
        </option>
        {children}
      </select>
    </label>
  );
}
