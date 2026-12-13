/*
 * Grouped horizontal bars drawn by hand in SVG (no chart package): one
 * group per row, one bar per series, on a fixed 0–100% scale. Series are
 * told apart by colour, by a legend, by their order in every group, and
 * by the value written at the end of each bar with the series' name for
 * screen readers. The same figures are in a hidden table. In Arabic the
 * bars grow from the right.
 */
import type { GroupedRow } from "../views/resultsParts";

export interface Series {
  name: string;
  /** The CSS class suffix of the series' colour: grouped-bars__bar--{tone}. */
  tone: "rag" | "graph";
}

export function GroupedBars({
  title,
  series,
  rows,
  rowLabel,
  format,
  itemHeading,
}: {
  title: string;
  series: Series[];
  rows: GroupedRow[];
  rowLabel: (key: string) => string;
  format: (value: number | null) => string;
  itemHeading: string;
}) {
  const ticks = [0, 25, 50, 75, 100];
  return (
    <figure className="grouped-bars">
      <figcaption className="visually-hidden">{title}</figcaption>
      <ul className="grouped-bars__legend">
        {series.map((item) => (
          <li key={item.name} className="grouped-bars__key">
            <span className={`grouped-bars__swatch grouped-bars__swatch--${item.tone}`} aria-hidden="true" />
            <span dir="auto">{item.name}</span>
          </li>
        ))}
      </ul>
      <div className="grouped-bars__rows" aria-hidden="true">
        {rows.map((row) => (
          <div className="grouped-bars__row" key={row.key}>
            <span className="grouped-bars__label">{rowLabel(row.key)}</span>
            <div className="grouped-bars__group">
              {series.map((item, index) => (
                <div className="grouped-bars__line" key={item.name}>
                  <svg className="grouped-bars__svg" focusable="false">
                    {ticks.slice(1).map((tick) => (
                      <line key={tick} className="grouped-bars__grid" x1={`${tick}%`} x2={`${tick}%`} y1="0" y2="100%" />
                    ))}
                    <rect
                      className={`grouped-bars__bar grouped-bars__bar--${item.tone}`}
                      x="0"
                      y="12%"
                      height="76%"
                      width={`${100 * row.shares[index]}%`}
                      rx="4"
                    >
                      <title>{`${rowLabel(row.key)}, ${item.name}: ${format(row.values[index])}`}</title>
                    </rect>
                  </svg>
                  <span className="grouped-bars__value">{format(row.values[index])}</span>
                </div>
              ))}
            </div>
          </div>
        ))}
        <div className="grouped-bars__row grouped-bars__axis">
          <span />
          <div className="grouped-bars__line">
            <span className="grouped-bars__ticks">
              {ticks.map((tick) => (
                <span key={tick}>{format(tick)}</span>
              ))}
            </span>
            <span />
          </div>
        </div>
      </div>
      <div className="visually-hidden">
        <table>
          <caption>{title}</caption>
          <thead>
            <tr>
              <th scope="col">{itemHeading}</th>
              {series.map((item) => (
                <th scope="col" key={item.name}>
                  {item.name}
                </th>
              ))}
            </tr>
          </thead>
          <tbody>
            {rows.map((row) => (
              <tr key={row.key}>
                <th scope="row">{rowLabel(row.key)}</th>
                {row.values.map((value, index) => (
                  <td key={series[index].name}>{format(value)}</td>
                ))}
              </tr>
            ))}
          </tbody>
        </table>
      </div>
    </figure>
  );
}
