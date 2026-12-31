import { createContext, type ComponentChildren, type JSX } from "preact";
import { useCallback, useContext, useRef, useState } from "preact/hooks";
import { Icon, Modal } from "./ui";

interface Question {
  title: string;
  text: string;
  action: string;
  danger?: boolean;
}
interface Feedback {
  notify: (text: string) => void;
  fail: (error: unknown) => void;
  ask: (question: Question) => Promise<boolean>;
}

const Context = createContext<Feedback>(null as unknown as Feedback);
export const useFeedback = (): Feedback => useContext(Context);

export function FeedbackProvider({ children }: { children: ComponentChildren }): JSX.Element {
  const [toast, setToast] = useState<{ text: string; bad: boolean } | null>(null);
  const [question, setQuestion] = useState<(Question & { answer: (yes: boolean) => void }) | null>(null);
  const timer = useRef(0);
  const show = useCallback((text: string, bad: boolean) => {
    clearTimeout(timer.current);
    setToast({ text, bad });
    timer.current = window.setTimeout(() => setToast(null), bad ? 9000 : 4500);
  }, []);
  const value = useRef<Feedback>({
    notify: (text) => show(text, false),
    fail: (error) => show(error instanceof Error ? error.message : "Something went wrong. Please try again.", true),
    ask: (next) =>
      new Promise((resolve) =>
        setQuestion({ ...next, answer: (yes) => { setQuestion(null); resolve(yes); } }),
      ),
  });
  return (
    <Context.Provider value={value.current}>
      {children}
      {question && (
        <Modal title={question.title} onClose={() => question.answer(false)}>
          <p>{question.text}</p>
          <footer>
            <button type="button" class="btn" onClick={() => question.answer(false)}>Cancel</button>
            <button type="button" class={`btn ${question.danger ? "danger" : "primary"}`} onClick={() => question.answer(true)}>{question.action}</button>
          </footer>
        </Modal>
      )}
      <div class="toasts" aria-live="polite" popover="manual" ref={(el) => {
        // The popover layer keeps messages above open dialogs.
        if (!el) return;
        if (el.matches(":popover-open")) el.hidePopover();
        if (toast) el.showPopover();
      }}>
        {toast && (
          <div class={`toast${toast.bad ? " bad" : ""}`}>
            <Icon name={toast.bad ? "triangle-alert" : "check"} />
            <span>{toast.text}</span>
            <button type="button" class="icon-btn" aria-label="Dismiss" onClick={() => setToast(null)}><Icon name="x" /></button>
          </div>
        )}
      </div>
    </Context.Provider>
  );
}
