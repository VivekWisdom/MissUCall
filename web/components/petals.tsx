/**
 * Marigold petals, once. The numbers only spread them out. `className` says where they fall,
 * and `third` is a colour that shows against what is behind them.
 */
export function Petals({ className, third }: { className: string; third: string }) {
  return (
    <div aria-hidden className={`petals pointer-events-none overflow-clip ${className}`}>
      {Array.from({ length: 26 }, (_, n) => (
        <span
          key={n}
          className="petal absolute top-0 h-5 w-3.5 rounded-[80%_10%_80%_10%]"
          style={
            {
              left: `${(n * 37) % 100}%`,
              background: ["#f2b134", "#f08a24", third][n % 3],
              "--time": `${2.4 + ((n * 7) % 10) / 6}s`,
              "--wait": `${((n * 5) % 12) / 14}s`,
              "--drift": `${((n * 29) % 9) - 4}rem`,
              "--turn": `${((n * 83) % 720) - 360}deg`,
            } as React.CSSProperties
          }
        />
      ))}
    </div>
  );
}
