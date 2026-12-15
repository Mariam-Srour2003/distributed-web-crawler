/*
 * The shared parts of every page, built once (P18, D-130): buttons,
 * fields, a segmented switch, cards, stat tiles, badges, tabs, a table,
 * an empty state, a loading skeleton, an error message and the page
 * header. Their look is in styles/app.css, from the theme tokens.
 */
import { useEffect, useState } from "react";
import type {
  ButtonHTMLAttributes,
  InputHTMLAttributes,
  ReactNode,
  SelectHTMLAttributes,
  TextareaHTMLAttributes,
} from "react";
import { Link } from "react-router-dom";

import { useI18n } from "../i18n";
import { countUpValue } from "./homeParts";
import { Icon } from "./icons";
import type { IconName } from "./icons";

export type Tone = "teal" | "warm" | "blue" | "violet" | "plain";
type Variant = "primary" | "warm" | "quiet" | "ghost";

function classes(...names: (string | false | null | undefined)[]): string {
  return names.filter(Boolean).join(" ");
}

/* --- buttons and fields ---------------------------------------------------- */

export function Button({
  variant = "primary",
  icon,
  className,
  children,
  type = "button",
  ...rest
}: ButtonHTMLAttributes<HTMLButtonElement> & { variant?: Variant; icon?: IconName }) {
  return (
    <button className={classes("button", `button--${variant}`, className)} type={type} {...rest}>
      {icon && <Icon name={icon} />}
      {children}
    </button>
  );
}

/** A link that looks like a button. */
export function ButtonLink({
  to,
  variant = "primary",
  icon,
  children,
}: {
  to: string;
  variant?: Variant;
  icon?: IconName;
  children: ReactNode;
}) {
  return (
    <Link className={classes("button", `button--${variant}`)} to={to}>
      {icon && <Icon name={icon} />}
      {children}
    </Link>
  );
}

export function Field({ label, help, children }: { label: string; help?: string; children: ReactNode }) {
  return (
    <label className="field">
      <span className="field__label">{label}</span>
      {children}
      {help && <span className="field__help">{help}</span>}
    </label>
  );
}

export function Input({ className, ...rest }: InputHTMLAttributes<HTMLInputElement>) {
  return <input className={classes("input", className)} {...rest} />;
}

export function TextArea({ className, ...rest }: TextareaHTMLAttributes<HTMLTextAreaElement>) {
  return <textarea className={classes("input", className)} {...rest} />;
}

export function Select({ className, ...rest }: SelectHTMLAttributes<HTMLSelectElement>) {
  return <select className={classes("input", className)} {...rest} />;
}

/** Two to four choices side by side; one is chosen. */
export function Segmented<T extends string>({
  label,
  options,
  value,
  onChange,
  dark,
}: {
  label: string;
  options: { value: T; label: string; hint?: string }[];
  value: T;
  onChange: (value: T) => void;
  dark?: boolean;
}) {
  return (
    <div className={classes("segmented", dark && "segmented--dark")} role="radiogroup" aria-label={label}>
      {options.map((option) => (
        <button
          key={option.value}
          type="button"
          role="radio"
          aria-checked={option.value === value}
          title={option.hint}
          className="segmented__option"
          onClick={() => onChange(option.value)}
        >
          {option.label}
        </button>
      ))}
    </div>
  );
}

/** Tabs that switch what a part of the page shows. */
export function Tabs<T extends string>({
  label,
  tabs,
  value,
  onChange,
}: {
  label: string;
  tabs: { value: T; label: string }[];
  value: T;
  onChange: (value: T) => void;
}) {
  return (
    <div className="tabs" role="tablist" aria-label={label}>
      {tabs.map((tab) => (
        <button
          key={tab.value}
          type="button"
          role="tab"
          aria-selected={tab.value === value}
          className="tabs__tab"
          onClick={() => onChange(tab.value)}
        >
          {tab.label}
        </button>
      ))}
    </div>
  );
}

/* --- surfaces -------------------------------------------------------------- */

/** A card with a coloured band, an icon, a title and an optional action. */
export function Card({
  title,
  icon,
  tone = "plain",
  action,
  heading = "h2",
  className,
  children,
}: {
  title?: ReactNode;
  icon?: IconName;
  tone?: Tone;
  action?: ReactNode;
  heading?: "h1" | "h2" | "h3";
  className?: string;
  children: ReactNode;
}) {
  const Heading = heading;
  return (
    <section className={classes("card", `card--${tone}`, className)}>
      {(title !== undefined || action !== undefined) && (
        <header className="card__head">
          {icon && (
            <span className="card__icon">
              <Icon name={icon} />
            </span>
          )}
          {title !== undefined && <Heading className="card__title">{title}</Heading>}
          {action !== undefined && <div className="card__action">{action}</div>}
        </header>
      )}
      {children}
    </section>
  );
}

/** The header of a page: what it is, what it is for, and its main action. */
export function PageHeader({
  icon,
  title,
  intro,
  action,
}: {
  icon: IconName;
  title: ReactNode;
  intro: ReactNode;
  action?: ReactNode;
}) {
  return (
    <header className="page-header">
      <span className="page-header__icon">
        <Icon name={icon} large />
      </span>
      <div className="page-header__text">
        <h1 className="page-header__title" dir="auto">
          {title}
        </h1>
        <p className="page-header__intro">{intro}</p>
      </div>
      {action && <div className="page-header__action">{action}</div>}
    </header>
  );
}

export function Badge({ tone = "plain", children }: { tone?: Tone | "ok" | "bad"; children: ReactNode }) {
  return <span className={classes("badge", `badge--tone-${tone}`)}>{children}</span>;
}

/** A table with its caption, scrolling sideways on a narrow screen. */
export function Table({ caption, children }: { caption?: string; children: ReactNode }) {
  return (
    <div className="table-wrap">
      <table className="table">
        {caption && <caption className="table__caption">{caption}</caption>}
        {children}
      </table>
    </div>
  );
}

/* --- numbers --------------------------------------------------------------- */

function prefersLessMotion(): boolean {
  return typeof window !== "undefined" && window.matchMedia("(prefers-reduced-motion: reduce)").matches;
}

const COUNT_MS = 700;

/** A number that counts up to `target` once, unless the browser asks for less motion. */
export function useCountUp(target: number | null): number | null {
  const [shown, setShown] = useState<number | null>(target === null || prefersLessMotion() ? target : 0);
  useEffect(() => {
    if (target === null || prefersLessMotion()) {
      setShown(target);
      return;
    }
    const start = performance.now();
    let frame = 0;
    const step = (now: number) => {
      const value = countUpValue(target, now - start, COUNT_MS);
      setShown(value);
      if (value !== target) {
        frame = requestAnimationFrame(step);
      }
    };
    frame = requestAnimationFrame(step);
    return () => cancelAnimationFrame(frame);
  }, [target]);
  return shown;
}

/** One number at a glance, with what it counts. */
export function StatTile({
  icon,
  label,
  value,
  text,
  hint,
  tone = "teal",
}: {
  icon: IconName;
  label: string;
  value?: number | null;
  /** A value that is not a count (a date): shown as it is. */
  text?: string;
  hint?: string;
  tone?: Tone;
}) {
  const { number } = useI18n();
  const counted = useCountUp(value ?? null);
  return (
    <div className={classes("stat-tile", `stat-tile--${tone}`)}>
      <span className="stat-tile__icon">
        <Icon name={icon} />
      </span>
      <span className="stat-tile__label">{label}</span>
      <span className={classes("stat-tile__value", text !== undefined && "stat-tile__value--text")}>
        {text ?? (counted === null ? <Skeleton lines={1} /> : number(counted))}
      </span>
      {hint && <span className="stat-tile__hint">{hint}</span>}
    </div>
  );
}

/* --- states ---------------------------------------------------------------- */

/** Grey lines where content will come, while it loads. */
export function Skeleton({ lines = 3 }: { lines?: number }) {
  const { t } = useI18n();
  return (
    <span className="skeleton" role="status" aria-label={t("app.loading")}>
      {Array.from({ length: lines }, (_, index) => (
        <span key={index} className="skeleton__line" />
      ))}
    </span>
  );
}

/** Nothing to show: says why, what to do next, and offers it. */
export function EmptyState({
  icon = "inbox",
  title,
  text,
  action,
  heading = false,
}: {
  icon?: IconName;
  title: string;
  text: string;
  action: ReactNode;
  /** The page's own heading, for a page that is only this state (not found). */
  heading?: boolean;
}) {
  return (
    <div className="empty">
      <span className="empty__icon">
        <Icon name={icon} large />
      </span>
      {heading ? <h1 className="empty__title">{title}</h1> : <p className="empty__title">{title}</p>}
      <p className="empty__text">{text}</p>
      <div className="empty__action">{action}</div>
    </div>
  );
}

/** A request that failed, in words, with a way to try again. */
export function ErrorMessage({ status, onRetry }: { status: number; onRetry?: () => void }) {
  const { t } = useI18n();
  return (
    <div className="error-message" role="alert">
      <Icon name="alert" />
      <span>
        {status === 0 ? t("app.unreachable") : status === 404 ? t("app.notFound") : t("app.failed")}
      </span>
      {onRetry && (
        <Button variant="quiet" onClick={onRetry}>
          {t("app.retry")}
        </Button>
      )}
    </div>
  );
}
