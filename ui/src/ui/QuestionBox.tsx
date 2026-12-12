/*
 * The question box of the Home page's hero and of the Ask page (P19
 * step 2): the question, the mode as a segmented switch (RAG |
 * GraphRAG | Both), on the Ask page a smaller site filter, and example
 * questions as chips in both languages.
 */
import { useState } from "react";
import type { FormEvent } from "react";
import { useNavigate } from "react-router-dom";

import { ApiError, api } from "../api";
import type { SiteInfo } from "../api";
import { useLoad } from "../hooks";
import { useI18n } from "../i18n";
import type { MessageKey } from "../i18n";
import { sendQuestion, useRemembered } from "../views/askSend";
import type { AskChoice } from "../views/compareParts";
import { Button, ErrorMessage, Segmented } from "./parts";

export const EXAMPLES: MessageKey[] = [
  "home.examples.single",
  "home.examples.landmark",
  "home.examples.otherLanguage",
  "home.examples.refused",
];

export function QuestionBox({
  hero,
  initialQuestion = "",
  initialChoice = "rag",
  withSite,
}: {
  /** The large dark box of the Home page. */
  hero?: boolean;
  initialQuestion?: string;
  initialChoice?: AskChoice;
  /** Show the site filter (the Ask page). */
  withSite?: boolean;
}) {
  const { t } = useI18n();
  const navigate = useNavigate();
  const [, rememberQuestion] = useRemembered();
  const [question, setQuestion] = useState(initialQuestion);
  const [choice, setChoice] = useState<AskChoice>(initialChoice);
  const [site, setSite] = useState("");
  const [sending, setSending] = useState(false);
  const [failed, setFailed] = useState<number | null>(null);
  const [sites] = useLoad<SiteInfo[]>(() => (withSite ? api.sites() : Promise.resolve([])), [withSite]);

  async function submit(event: FormEvent) {
    event.preventDefault();
    if (question.trim().length < 3) {
      return;
    }
    setSending(true);
    setFailed(null);
    try {
      const address = await sendQuestion(question, choice, site);
      rememberQuestion(question, choice, address);
      setSending(false);
      navigate(address);
    } catch (error) {
      setFailed(error instanceof ApiError ? error.status : 0);
      setSending(false);
    }
  }

  const id = hero ? "home-question" : "ask-question";
  return (
    <div className={hero ? "qbox qbox--hero" : "qbox"}>
      <form className="qbox__form" onSubmit={submit}>
        <label className="visually-hidden" htmlFor={id}>
          {t("ask.question")}
        </label>
        <textarea
          id={id}
          className="qbox__input"
          dir="auto"
          rows={hero ? 1 : 2}
          maxLength={500}
          placeholder={t("home.placeholder")}
          value={question}
          onChange={(event) => setQuestion(event.target.value)}
          onKeyDown={(event) => {
            // Enter sends, Shift+Enter makes a new line.
            if (event.key === "Enter" && !event.shiftKey) {
              event.preventDefault();
              event.currentTarget.form?.requestSubmit();
            }
          }}
        />
        <div className="qbox__controls">
          <Segmented
            dark={hero}
            label={t("ask.mode")}
            value={choice}
            onChange={setChoice}
            options={[
              { value: "rag", label: t("home.modeRag"), hint: t("ask.modes.rag") },
              { value: "graph", label: t("home.modeGraph"), hint: t("ask.modes.graph") },
              { value: "both", label: t("ask.both.label"), hint: t("ask.both.hint") },
            ]}
          />
          {withSite && (
            <label className="qbox__site">
              <span className="qbox__site-label">{t("search.site")}</span>
              <select className="input input--small" value={site} onChange={(event) => setSite(event.target.value)}>
                <option value="">{t("app.all")}</option>
                {sites.state === "ready" &&
                  sites.data
                    .filter((item) => !item.test)
                    .map((item) => (
                      <option key={item.key} value={item.key}>
                        {item.name}
                      </option>
                    ))}
              </select>
            </label>
          )}
          <Button type="submit" variant="warm" icon="arrow" disabled={sending || question.trim().length < 3}>
            {sending ? t("ask.sending") : t("home.ask")}
          </Button>
        </div>
      </form>
      {choice === "both" && <p className="qbox__note">{t("ask.both.note")}</p>}
      {failed !== null && <ErrorMessage status={failed} />}
      <div className="qbox__examples">
        <span className="qbox__examples-label">{t("home.tryOne")}</span>
        <ul className="chips">
          {EXAMPLES.map((key) => (
            <li key={key}>
              <button
                className={hero ? "chip chip--hero" : "chip chip--button"}
                type="button"
                dir="auto"
                onClick={() => setQuestion(t(key))}
              >
                {t(key)}
              </button>
            </li>
          ))}
        </ul>
      </div>
    </div>
  );
}
