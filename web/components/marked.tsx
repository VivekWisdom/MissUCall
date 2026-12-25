import { Fragment } from "react";

type Props = {
  text: string;
  /** Shows one marked part. `at` counts them from 0. */
  children: (marked: string, at: number) => React.ReactNode;
};

/** A whole sentence with [marked] parts, so that each language can put them where it needs them. */
export function Marked({ text, children }: Props) {
  return text
    .split(/\[(.*?)\]/)
    .map((part, at) => (
      <Fragment key={at}>{at % 2 ? children(part, (at - 1) / 2) : part}</Fragment>
    ));
}
