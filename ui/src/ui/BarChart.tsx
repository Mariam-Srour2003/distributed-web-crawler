/*
 * A horizontal bar chart drawn by hand in SVG (no chart package). One
 * series, one colour, so no legend: the label and the value of each bar
 * are written beside it. Each bar has a tooltip, and the same figures are
 * in a table for screen readers. In Arabic the bars grow from the right.
 */
import { useI18n } from "../i18n";
import { bars, ticks } from "./homeParts";
import type { BarInput } from "./homeParts";

export function BarChart({
  title,
  rows,
  tone = "teal",
  format,
  valueHeading,
}: {
  title: string;
  rows: BarInput[];
  tone?: "teal" | "warm";
  format: (value: number) => string;
  valueHeading: string;
}) {
  const { t } = useI18n();
  const chart = bars(rows);
  const grid = ticks(chart.scale);
  return (
    <figure className={`bar-chart bar-chart--${tone}`}>
      <div className="bar-chart__rows" aria-hidden="true">
        {chart.bars.map((bar) => (
          <div className="bar-chart__row" key={bar.key}>
            <span className="bar-chart__label" dir="auto" title={bar.label}>
              {bar.label}
            </span>
            <svg className="bar-chart__svg" focusable="false">
              {grid.slice(1).map((tick) => (
                <line
                  key={tick}
                  className="bar-chart__grid"
                  x1={`${(100 * tick) / chart.scale}%`}
                  x2={`${(100 * tick) / chart.scale}%`}
                  y1="0"
                  y2="100%"
                />
              ))}
              <rect className="bar-chart__bar" x="0" y="20%" height="60%" width={`${100 * bar.share}%`} rx="4">
                <title>{`${bar.label}: ${format(bar.value)}${bar.detail ? ` (${bar.detail})` : ""}`}</title>
              </rect>
            </svg>
            <span className="bar-chart__value">{format(bar.value)}</span>
          </div>
        ))}
        <div className="bar-chart__row bar-chart__axis">
          <span />
          <span className="bar-chart__ticks">
            {grid.map((tick) => (
              <span key={tick}>{format(tick)}</span>
            ))}
          </span>
          <span />
        </div>
      </div>
      {/* A table ignores the hiding rule's width and widened the phone page:
          the wrapper is hidden instead, and clips the table inside it. */}
      <div className="visually-hidden">
        <table>
          <caption>{title}</caption>
          <thead>
            <tr>
              <th scope="col">{t("home.chartItem")}</th>
              <th scope="col">{valueHeading}</th>
            </tr>
          </thead>
          <tbody>
            {chart.bars.map((bar) => (
              <tr key={bar.key}>
                <th scope="row">{bar.label}</th>
                <td>
                  {format(bar.value)}
                  {bar.detail ? ` (${bar.detail})` : ""}
                </td>
              </tr>
            ))}
          </tbody>
        </table>
      </div>
    </figure>
  );
}
