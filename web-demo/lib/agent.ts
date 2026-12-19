export type Target = "green" | "blue" | "next";
export type Action = Target | "type" | "up" | "down";
export type Layout = { epoch: number; order: Target[] };
export type Port = {
  read: () => Layout;
  dispatch: (action: Action) => boolean;
};
type Plan = Action[] | "clarify" | "unknown";
export const normalize = (s: string) =>
  s
    .trim()
    .toLowerCase()
    .replace(/[.,!?]/g, "")
    .replace(/\s+/g, " ");
export function plan(text: string, layout: Layout): Plan {
  const s = normalize(text);
  if (/^click (the )?button$/.test(s)) return "clarify";
  if (/^click (the )?left ?most button$/.test(s)) return [layout.order[0]];
  if (
    /^(actually )?click (the )?(blue|green|next)( button)?( instead)?$/.test(s)
  )
    return [s.match(/blue|green|next/)![0] as Target];
  if (s === "click next and type hello" || s === "click next then type hello")
    return ["next", "type"];
  if (s === "type hello") return ["type"];
  if (s === "scroll up" || s === "scroll down")
    return [s.endsWith("up") ? "up" : "down"];
  return "unknown";
}
export const wait = (ms: number, signal: AbortSignal) =>
  new Promise<void>((resolve, reject) => {
    const timer = setTimeout(resolve, ms);
    const abort = () => {
      clearTimeout(timer);
      reject(new DOMException("Interrupted", "AbortError"));
    };
    if (signal.aborted) abort();
    else signal.addEventListener("abort", abort, { once: true });
  });
export type Phase =
  | "Ready"
  | "Listening"
  | "Planning"
  | "Dispatching"
  | "Completed"
  | "Clarify"
  | "Rejected"
  | "Stopped";
type State = {
  revision: number;
  phase: Phase;
  instruction: string;
  notice: string;
  history: { id: number; label: string; kind: "event" | "action" | "reject" }[];
  cancelled: number;
  stale: number;
  actions: number;
  samples: number[];
  delay: number;
};
export class Agent {
  private state: State = {
    revision: 0,
    phase: "Ready",
    instruction: "",
    notice: "",
    history: [],
    cancelled: 0,
    stale: 0,
    actions: 0,
    samples: [],
    delay: 0,
  };
  private listeners = new Set<() => void>();
  private controller?: AbortController;
  private serial = 0;
  constructor(
    private port: Port,
    private sleep = wait,
    private now = () => performance.now(),
  ) {}
  get = () => this.state;
  subscribe = (listener: () => void) => {
    this.listeners.add(listener);
    return () => {
      this.listeners.delete(listener);
    };
  };
  private change(patch: Partial<State>) {
    this.state = { ...this.state, ...patch };
    this.listeners.forEach((l) => l());
  }
  private log(label: string, kind: "event" | "action" | "reject" = "event") {
    this.change({
      history: [
        { id: ++this.serial, label, kind },
        ...this.state.history,
      ].slice(0, 20),
    });
  }
  private replace() {
    const prior = this.controller;
    this.controller = undefined;
    if (prior) {
      prior.abort();
      this.change({ cancelled: this.state.cancelled + 1 });
      this.log("Cancelled revision " + this.state.revision, "reject");
    }
    this.change({ revision: this.state.revision + 1, notice: "" });
  }
  listen() {
    if (this.state.phase === "Stopped") return;
    this.replace();
    this.change({ phase: "Listening", instruction: "" });
  }
  endListening() {
    if (this.state.phase === "Listening") this.change({ phase: "Ready" });
  }
  stop() {
    if (this.state.phase === "Stopped") return;
    this.replace();
    this.change({
      phase: "Stopped",
      instruction: "Stop",
      notice: "Input paused. Resume to accept a new command.",
    });
    this.log("Emergency stop", "reject");
  }
  resume() {
    if (this.state.phase === "Stopped") {
      this.change({ phase: "Ready", instruction: "", notice: "" });
      this.log("Session resumed");
    }
  }
  layoutChanged() {
    this.log("Button layout swapped");
  }
  dispose() {
    this.controller?.abort();
    this.controller = undefined;
  }
  async submit(text: string, delay = 350) {
    if (!text.trim() || this.state.phase === "Stopped") return;
    if (["stop", "emergency stop"].includes(normalize(text))) {
      this.stop();
      return;
    }
    const started = this.now();
    this.replace();
    const token = (this.controller = new AbortController());
    const rev = this.state.revision;
    const layout = this.port.read();
    const valid = () =>
      this.controller === token &&
      !token.signal.aborted &&
      rev === this.state.revision &&
      this.state.phase !== "Stopped";
    this.change({
      phase: "Planning",
      instruction: text.trim().slice(0, 150),
      delay,
    });
    try {
      await this.sleep(delay, token.signal);
      if (!valid()) return;
      const result = plan(text, layout);
      if (typeof result === "string") {
        this.change({
          phase: "Clarify",
          notice:
            result === "clarify"
              ? "Which button? Say “click green”, “click blue” or “click next”."
              : "Try a command from the guided scenarios. Only sandbox actions are supported.",
        });
        this.log("Clarification requested");
        return;
      }
      for (const [i, action] of result.entries()) {
        if (i) await this.sleep(260, token.signal);
        if (!valid()) return;
        this.change({ phase: "Dispatching" });
        const latest = this.port.read();
        if (
          layout.epoch !== latest.epoch ||
          layout.order.join() !== latest.order.join()
        ) {
          this.change({
            phase: "Rejected",
            stale: this.state.stale + 1,
            notice:
              "Layout changed. Stale action rejected. Run again to use the new layout.",
          });
          this.log("Rejected stale layout", "reject");
          return;
        }
        const elapsed = this.now() - started;
        if (!valid()) return;
        if (elapsed > delay + 1800 || !this.port.dispatch(action)) {
          this.change({
            phase: "Rejected",
            notice: "Expired or unavailable target. Try again.",
          });
          this.log("Dispatch blocked", "reject");
          return;
        }
        const samples = i
          ? this.state.samples
          : [elapsed, ...this.state.samples].slice(0, 100);
        this.change({ actions: this.state.actions + 1, samples });
        this.log(
          {
            green: "Clicked Green",
            blue: "Clicked Blue",
            next: "Clicked Next",
            up: "Scrolled up",
            down: "Scrolled down",
            type: "Typed “hello”",
          }[action],
          "action",
        );
      }
      this.change({ phase: "Completed" });
    } catch {
      if (valid()) {
        this.change({ phase: "Rejected", notice: "Action failed. Try again." });
        this.log("Action failed", "reject");
      }
    } finally {
      if (this.controller === token) this.controller = undefined;
    }
  }
}
