"use client";
import { useState, useRef, useEffect, useSyncExternalStore, useId } from "react";
import {
  Activity,
  ArrowUpRight,
  AudioLines,
  ChevronRight,
  Circle,
  Code2,
  Command,
  FileText,
  Gauge,
  History,
  Layers,
  Mic,
  Monitor,
  MousePointer2,
  MoveRight,
  PanelTop,
  RefreshCw,
  Send,
  ShieldCheck,
  Shuffle,
  Square,
  SquarePen,
  Triangle,
  Undo2,
  Volume2,
  Zap,
} from "lucide-react";
import { Agent, type Target, type Layout } from "../lib/agent";
import { Voice, engine } from "../lib/speech";
import visual from "../../benchmarks/gemini-visual/summary.json";
import published from "../../benchmarks/human-fast/summary.json";

const repo = "https://github.com/harishdtu/skypulse-ai";
const scenarios = [
  {
    name: "Basic action",
    icon: Mic,
    detail:
      "Hold the mic and say “Click the green button”, or run the example.",
    start: "Click the green button",
    cta: "Try example",
  },
  {
    name: "Interrupt",
    icon: Undo2,
    detail:
      "Start a slow Blue click. Before it finishes, replace it with Green.",
    start: "Click the blue button",
    cta: "Start Blue",
  },
  {
    name: "Stale layout",
    icon: Shuffle,
    detail:
      "Plan a leftmost click. Swap the layout before dispatch to invalidate the target.",
    start: "Click the leftmost button",
    cta: "Plan click",
  },
  {
    name: "Clarify",
    icon: Command,
    detail:
      "Leave the target unspecified. The agent should ask which button you mean.",
    start: "Click the button",
    cta: "Ask agent",
  },
  {
    name: "Stop",
    icon: Square,
    detail:
      "Start a slow action. Press Emergency stop or Escape before it lands.",
    start: "Click next and type hello",
    cta: "Start action",
  },
];
const prompts = [
  "Click the green button",
  "Click the blue button",
  "Scroll down",
  "Scroll up",
  "Type hello",
  "Click next and type hello",
  "Actually click green instead",
  "Click the leftmost button",
  "Click the button",
  "Stop",
];
const entries = [
  "Review action queue",
  "Check the active revision",
  "Verify button positions",
  "Inspect the scroll target",
  "Review the latest event",
  "Return to the top",
];
const initial: Layout = { epoch: 0, order: ["blue", "green", "next"] };
const capitalize = (s: string) => s[0].toUpperCase() + s.slice(1);
const durations = (values: number[], percent: number) =>
  values.length
    ? Math.round(
        [...values].sort((a, b) => a - b)[
          Math.ceil(values.length * percent) - 1
        ],
      ) + " ms"
    : "—";

function PulseMark() {
  const gradientId = useId();
  return (
    <svg className="pulse-mark" viewBox="0 0 52 52" fill="none" aria-hidden="true">
      <defs>
        <linearGradient id={gradientId} gradientUnits="userSpaceOnUse" x1="0" y1="0" x2="52" y2="52">
          <stop stopColor="#9FFFE0" />
          <stop offset=".55" stopColor="#72D7FF" />
          <stop offset="1" stopColor="#BDA7FF" />
        </linearGradient>
      </defs>
      <rect x="2.5" y="2.5" width="47" height="47" rx="15" fill="#091524" stroke={`url(#${gradientId})`} strokeOpacity=".48"/>
      <path d="M9 27h9l5-12 6 23 5-11h9" stroke={`url(#${gradientId})`} strokeWidth="3.4" strokeLinecap="round" strokeLinejoin="round"/>
      <circle cx="43" cy="27" r="2.3" fill="#A6FFE2"/>
    </svg>
  );
}

function Vista() {
  return (
    <svg
      className="vista"
      viewBox="0 0 900 500"
      preserveAspectRatio="none"
      aria-hidden="true"
    >
      <defs>
        <linearGradient id="sky" x2="0" y2="1">
          <stop stopColor="#172349" />
          <stop offset=".45" stopColor="#5064ad" />
          <stop offset=".68" stopColor="#e0a5be" />
          <stop offset="1" stopColor="#ffba96" />
        </linearGradient>
        <radialGradient id="glow">
          <stop stopColor="#ffc490" stopOpacity=".86" />
          <stop offset="1" stopColor="#ff9aaa" stopOpacity="0" />
        </radialGradient>
        <pattern
          id="stars"
          width="137"
          height="93"
          patternUnits="userSpaceOnUse"
        >
          <circle cx="21" cy="32" r="1" fill="#fff" opacity=".65" />
          <circle cx="65" cy="76" r=".8" fill="#fff" opacity=".4" />
          <circle cx="115" cy="14" r="1.2" fill="#fff" opacity=".5" />
        </pattern>
      </defs>
      <path fill="url(#sky)" d="M0 0H900V500H0z" />
      <path fill="url(#stars)" d="M0 0H900V250H0z" />
      <ellipse fill="url(#glow)" cx="810" cy="269" rx="215" ry="170" />
      <circle cx="820" cy="245" r="41" fill="#ffe0bc" />
      <path
        fill="#6265a6"
        d="M0 193L118 264 211 257 413 367 691 306 780 282 835 306 900 244V500H0Z"
      />
      <path
        fill="#404e91"
        d="M0 254L78 220 116 241 163 238 260 318 516 395 740 345 850 310 900 322V500H0Z"
      />
      <path
        fill="#263978"
        d="M0 270L60 315 148 327 334 428 606 425 773 374 900 336V500H0Z"
      />
      <path
        fill="#18265a"
        d="M0 340L140 400 286 439 402 461 654 447 806 389 900 386V500H0Z"
      />
      <path
        fill="#101a40"
        d="M0 389Q92 401 188 445T498 485Q679 478 900 412V500H0Z"
      />
    </svg>
  );
}

export default function Home() {
  const current = useRef(initial);
  const [layout, setLayout] = useState(initial);
  const [page, setPage] = useState(1),
    [last, setLast] = useState(""),
    [scenario, choose] = useState(0);
  const [input, setInput] = useState(""),
    [partial, setPartial] = useState(""),
    [final, setFinal] = useState(""),
    [error, setError] = useState("");
  const [supported, setSupported] = useState<boolean | null>(null);
  const [agent] = useState(
    () =>
      new Agent({
        read: () => {
          const host = document.getElementById("sandbox");
          const order = Array.from(
            host?.querySelectorAll<HTMLButtonElement>("[data-target]") || [],
            (btn) => btn.dataset.target as Target,
          );
          return { epoch: Number(host?.dataset.epoch), order };
        },
        dispatch(action) {
          const host = document.getElementById("sandbox");
          if (!host?.isConnected) return false;
          if (action === "type") {
            const el = host.querySelector("textarea");
            if (!el || !host.contains(el) || el.disabled) return false;
            if (
              el.value.length - (el.selectionEnd - el.selectionStart) + 5 >
              el.maxLength
            )
              return false;
            el.setRangeText("hello", el.selectionStart, el.selectionEnd, "end");
            el.dispatchEvent(new Event("input", { bubbles: true }));
            setLast("Typed hello");
            return true;
          }
          if (action === "up" || action === "down") {
            const el = host.querySelector<HTMLDivElement>(".list");
            if (!el || !host.contains(el)) return false;
            el.scrollBy({
              top: (action === "up" ? -1 : 1) * el.clientHeight,
              behavior: "instant",
            });
            setLast("Scroll " + action);
            return true;
          }
          const btn = host.querySelector<HTMLButtonElement>(
            '[data-target="' + action + '"]',
          );
          if (!btn || btn.disabled || !btn.getClientRects().length)
            return false;
          btn.click();
          return true;
        },
      }),
  );
  const state = useSyncExternalStore(agent.subscribe, agent.get, agent.get);
  const [voice] = useState(
    () =>
      new Voice(
        setPartial,
        (s) => {
          setPartial("");
          setFinal(s);
          void agent.submit(s);
        },
        (s) => {
          setPartial("");
          setError(s);
          agent.endListening();
        },
      ),
  );
  const stopped = state.phase === "Stopped";
  function stop() {
    voice.cancel();
    setPartial("");
    agent.stop();
  }
  useEffect(() => {
    const detect = () => setSupported(!!engine());
    const timer = setTimeout(detect, 0);
    const escape = (e: KeyboardEvent) => {
      if (e.key === "Escape") {
        voice.cancel();
        setPartial("");
        agent.stop();
      }
    };
    window.addEventListener("keydown", escape);
    return () => {
      clearTimeout(timer);
      window.removeEventListener("keydown", escape);
      voice.cancel();
      agent.dispose();
    };
  }, [agent, voice]);
  function talk() {
    if (stopped || agent.get().phase === "Listening") return;
    const factory = engine();
    if (!factory) {
      setError("Speech unavailable. Type a command below.");
      return;
    }
    setError("");
    setPartial("");
    setFinal("");
    agent.listen();
    voice.start(factory);
  }
  function run(command: string, delay?: number) {
    if (stopped || !command.trim()) return;
    voice.cancel();
    setPartial("");
    setError("");
    setInput("");
    void agent.submit(command, delay);
  }
  function swap() {
    const next = {
      epoch: current.current.epoch + 1,
      order: [...current.current.order].reverse(),
    };
    current.current = next;
    setLayout(next);
    agent.layoutChanged();
  }
  function click(target: Target) {
    setLast(capitalize(target));
    if (target === "next") setPage((p) => p + 1);
  }
  const s = scenarios[scenario];
  const planning = state.phase === "Planning";
  const replace = planning && scenario === 1 && state.instruction === s.start;
  const move = planning && scenario === 2 && state.instruction === s.start;
  const mic = state.phase === "Listening";
  return (
    <>
      <header>
        <nav>
          <a className="brand" href="#">
            <span className="brand-glyph"><PulseMark /></span>
            <span className="brand-word"><span className="brand-name">SkyPulse <b>AI</b></span></span>
          </a>
          <span className="nav-edition">EXPERIMENTAL LAB <span className="edition-dot" /></span>
          <a href="#how" className="navlink">
            How it works
          </a>
          <a
            className="git"
            aria-label="GitHub repository"
            href={repo}
            target="_blank"
            rel="noreferrer"
          >
            <Code2 /> GitHub <ArrowUpRight />
          </a>
          <button
            className={stopped ? "resume" : "halt"}
            onClick={stopped ? () => agent.resume() : stop}
          >
            {stopped ? <RefreshCw /> : <Square fill="currentColor" />}
            {stopped ? "Resume" : "Emergency stop"}
          </button>
        </nav>
      </header>
      <main>
        <div className="title hero">
          <div className="hero-copy">
            <div className="hero-kicker"><span className="kicker-line" /> THE NEXT GENERATION OF COMPUTER USE <span className="kicker-star">✳</span></div>
            <h1>Agent <em>playground.</em></h1>
            <p>Give an instruction. Change your mind. Watch the system adapt — safely, instantly, and in full view.</p>
            <div className="hero-pills">
              <span><ShieldCheck /> Revision-safe actions</span>
              <span><Zap /> Interruptible inference</span>
              <span><Activity /> Live telemetry</span>
            </div>
            <button className="hero-action" onClick={() => run("Click the green button")} disabled={stopped}>
              Launch a demo <ArrowUpRight />
            </button>
          </div>
          <div className="hero-art" aria-hidden="true">
            <div className="hero-ring hero-ring-outer" />
            <div className="hero-ring hero-ring-middle" />
            <div className="hero-ring hero-ring-inner" />
            <div className="hero-core"><PulseMark /></div>
            <div className="orbit-dot dot-one" /><div className="orbit-dot dot-two" />
            <div className="hero-art-caption">OBSERVE <span>↗</span> DECIDE <span>↗</span> ACT</div>
          </div>
          <span className="tag"><i /> Mock inference</span>
        </div>
        <section className="guide" aria-label="Guided scenarios">
          <div className="tabs">
            {scenarios.map((item, i) => (
              <button
                key={item.name}
                aria-pressed={i === scenario}
                onClick={() => choose(i)}
              >
                <item.icon />
                <span className="tab-index" aria-hidden="true">0{i + 1}</span>
                {item.name}
              </button>
            ))}
          </div>
          <div className="instruction">
            <div className="guide-copy">
              <span className="guide-label">SCENARIO {String(scenario + 1).padStart(2, "0")} / 05</span>
              <span>{s.detail}</span>
            </div>
            <button
              disabled={stopped}
              onClick={() =>
                replace
                  ? run(prompts[6])
                  : move
                    ? swap()
                    : run(s.start, [1, 2, 4].includes(scenario) ? 5000 : 350)
              }
            >
              {replace ? "Replace with Green" : move ? "Swap now" : s.cta}
              <MoveRight />
            </button>
          </div>
        </section>
        <div className="grid">
          <div className="left">
            <section className="desktop card" aria-label="Virtual desktop">
              <div className="bar">
                <Monitor />
                Virtual desktop <span className="spacer" />
                <span className="muted">Layout {layout.epoch + 1}</span>
                <button onClick={swap} disabled={stopped}>
                  <Shuffle />
                  Swap layout
                </button>
              </div>
              <div className="wall" id="sandbox" data-epoch={layout.epoch}>
                <Vista />
                <div className="window">
                  <div className="windowbar">
                    <span className="lights">
                      <i />
                      <i />
                      <i />
                    </span>
                    <span className="workspace-name"><PanelTop /> Workspace</span>
                    <span>Page {String(page).padStart(2, "0")}</span>
                  </div>
                  <div className="work">
                    <div className="targets">
                      {layout.order.map((t) => (
                        <button
                          key={t}
                          data-target={t}
                          disabled={stopped}
                          className={t}
                          onClick={() => click(t)}
                        >
                          {t === "blue" ? (
                            <Circle />
                          ) : t === "green" ? (
                            <Triangle />
                          ) : (
                            <ChevronRight />
                          )}
                          {capitalize(t)}
                        </button>
                      ))}
                    </div>
                    <div className="tools">
                      <label>
                        <span>
                          <SquarePen />
                          Text editor
                        </span>
                        <textarea
                          disabled={stopped}
                          placeholder="Type here…"
                          aria-label="Text editor"
                          maxLength={500}
                        />
                      </label>
                      <div>
                        <span>
                          <Layers />
                          Task list
                        </span>
                        <div
                          className="list"
                          tabIndex={0}
                          role="region"
                          aria-label="Scrollable task list"
                        >
                          {entries.map((x, i) => (
                            <div key={x}>
                              <small>{i + 1}</small>
                              {x}
                            </div>
                          ))}
                        </div>
                      </div>
                    </div>
                    <div className="foot">
                      <MousePointer2 />
                      Last action{" "}
                      <strong data-testid="last">{last || "None yet"}</strong>
                    </div>
                  </div>
                </div>
              </div>
            </section>
            <section className="card controls">
              <form
                onSubmit={(e) => {
                  e.preventDefault();
                  run(input);
                }}
              >
                <button
                  className={"mic " + (mic ? "listening" : "")}
                  type="button"
                  disabled={stopped || supported === false}
                  onPointerDown={(e) => {
                    if (e.button === 0) {
                      e.currentTarget.setPointerCapture(e.pointerId);
                      talk();
                    }
                  }}
                  onPointerUp={() => voice.release()}
                  onPointerCancel={() => {
                    voice.cancel();
                    setPartial("");
                    agent.endListening();
                  }}
                  onBlur={() => voice.release()}
                  onKeyDown={(e) => {
                    if ([" ", "Enter"].includes(e.key)) {
                      e.preventDefault();
                      if (!e.repeat) talk();
                    }
                  }}
                  onKeyUp={(e) => {
                    if ([" ", "Enter"].includes(e.key)) voice.release();
                  }}
                  onContextMenu={(e) => e.preventDefault()}
                >
                  {mic ? <AudioLines /> : <Mic />}
                  {mic ? "Listening…" : "Hold to talk"}
                </button>
                <div className="field">
                  <input
                    disabled={stopped}
                    value={input}
                    onChange={(e) => setInput(e.target.value)}
                    placeholder="Type a command…"
                    aria-label="Command"
                    maxLength={150}
                  />
                  <button
                    disabled={!input.trim() || stopped}
                    aria-label="Send command"
                  >
                    <Send />
                  </button>
                </div>
              </form>
              <p className={error ? "error" : "caption"} role="status">
                {error ||
                  (supported === false
                    ? "Web Speech unavailable here. Type a command or try Chrome."
                    : "Browser Web Speech · English (India) · Your browser may send audio to its speech service.")}
              </p>
              <details>
                <summary>All 10 commands</summary>
                <div className="examples">
                  {prompts.map((x) => (
                    <button disabled={stopped} key={x} onClick={() => run(x)}>
                      {x}
                    </button>
                  ))}
                </div>
              </details>
            </section>
          </div>
          <aside className="card session">
            <div className="bar">
              <Activity />
              Session monitor
              <span className="spacer" />
              <span className={"status " + state.phase} role="status">
                <i />
                {state.phase}
              </span>
            </div>
            <div className="body">
              <div className="eyebrow">
                Current instruction{" "}
                <span>REV {String(state.revision).padStart(2, "0")}</span>
              </div>
              <div className="current">
                {state.instruction || "Waiting for a command…"}
              </div>
              {planning && (
                <div className="progress" key={state.revision}>
                  <i style={{ animationDuration: state.delay + "ms" }} />
                </div>
              )}
              {state.notice && (
                <p role="status" className="notice">
                  {state.notice}
                </p>
              )}
              {state.phase === "Clarify" && (
                <div className="examples">
                  {["Green", "Blue", "Next"].map((x) => (
                    <button key={x} onClick={() => run("Click " + x)}>
                      {x}
                    </button>
                  ))}
                </div>
              )}
              <div className="speech">
                <Volume2 />
                Partial <span>{partial || "—"}</span>
              </div>
              <div className="speech">
                <AudioLines />
                Final <span>{final || "—"}</span>
              </div>
              <div className="rule" />
              <h3>
                <Gauge />
                Browser latency
              </h3>
              <div className="numbers">
                <div>
                  <span>Latest</span>
                  <b>
                    {state.samples.length
                      ? Math.round(state.samples[0]) + " ms"
                      : "—"}
                  </b>
                </div>
                <div>
                  <span>P50</span>
                  <b>{durations(state.samples, 0.5)}</b>
                </div>
                <div>
                  <span>P95</span>
                  <b>{durations(state.samples, 0.95)}</b>
                </div>
              </div>
              <p className="caption">
                Intent to first dispatch · {state.samples.length} samples
              </p>
              <div className="counts">
                {[
                  ["Actions", state.actions],
                  ["Cancelled", state.cancelled],
                  ["Stale", state.stale],
                ].map(([n, v]) => (
                  <span key={n}>
                    {n} <b>{v}</b>
                  </span>
                ))}
              </div>
              <div className="rule" />
              <h3>
                <History />
                Action history
              </h3>
              <div className="history" aria-live="polite">
                {state.history.length ? (
                  state.history.map((item) => (
                    <div key={item.id} className={item.kind}>
                      <i />
                      {item.label}
                      <small>#{item.id}</small>
                    </div>
                  ))
                ) : (
                  <div className="empty">Session events will appear here.</div>
                )}
              </div>
            </div>
          </aside>
        </div>
        <section className="card evidence">
          <div className="bar">
            <Zap />
            Windows benchmark <span className="spacer" />
            <a href={repo + "/blob/main/docs/BENCHMARK_REPORT.md"}>
              View report <ArrowUpRight />
            </a>
          </div>
          <p>
            Published Windows measurements · Human speech with local Vosk and
            mock inference. Separate from this browser session.
          </p>
          <div className="results">
            {[
              [published.correct + "/" + published.trials, "Correct outcomes"],
              [published.exact_rate * 100 + "%", "Exact recognition"],
              [published.ordinary_end_ms.p50 + " ms", "Ordinary P50"],
              [published.ordinary_end_ms.p95 + " ms", "Ordinary P95"],
              [
                published.observed_cancel_ack_ms.p50 + " ms",
                "Cancel acknowledgment",
              ],
              ["7/7", "Ordinary actions under 1 s"],
            ].map(([value, label]) => (
              <div key={label}>
                <b>{value}</b>
                <span>{label}</span>
              </div>
            ))}
          </div>
          <p>
            Ordinary latency runs from estimated speech end to dispatch (7
            tasks). One cancellation was measured.
          </p>
        </section>
        <section className="card evidence">
          <div className="bar">
            <Zap />
            Live Gemini · Windows
            <span className="spacer" />
            <a href={repo + "/blob/main/benchmarks/gemini-visual/summary.json"}>
              Evidence <ArrowUpRight />
            </a>
          </div>
          <p>
            Published visual trial · {visual.model} received a screenshot and a
            text instruction to click the leftmost button. Windows confirmed
            the click on {visual.actual_target.toUpperCase()}.
          </p>
          <div className="results">
            {[
              [visual.correct + "/" + visual.trials, "Correct outcome"],
              [visual.inference_ms + " ms", "Inference"],
              [visual.intent_ms + " ms", "Intent to dispatch"],
              [visual.verified_ms + " ms", "Intent to verified"],
              [String(visual.requests), "API request"],
              [String(visual.tokens.totalTokenCount), "Total tokens"],
            ].map(([value, label]) => (
              <div key={label}>
                <b>{value}</b>
                <span>{label}</span>
              </div>
            ))}
          </div>
          <p>
            One trial exceeded one second. General accuracy and voice-to-Gemini
            latency remain unmeasured. Local commands can skip the cloud round
            trip. This browser uses mock inference.
          </p>
        </section>
        <section id="how">
          <div className="how-header"><span className="section-eyebrow">THE ARCHITECTURE</span><h2>Designed to <em>stay in control.</em></h2><p>Three simple principles power the whole experience.</p></div>
          <div className="how">
            {[
              [
                AudioLines,
                "Listen",
                "Type or hold to talk. Only final speech can run a command. Starting speech interrupts pending work.",
              ],
              [
                PanelTop,
                "Plan",
                "A local parser and asynchronous timer simulate inference. Each command gets a new revision. Slow scenarios wait five seconds.",
              ],
              [
                ShieldCheck,
                "Validate",
                "AbortController cancels pending plans. Each action rechecks its revision and button layout before touching the virtual desktop.",
              ],
            ].map(([Icon, title, detail]) => (
              <article key={String(title)}>
                <Icon />
                <h3>{String(title)}</h3>
                <p>{String(detail)}</p>
              </article>
            ))}
          </div>
          <p>
            This demo controls only the workspace above. It has no access to
            your desktop, files or other tabs. The Windows app uses screen
            capture and targeted OS input.
          </p>
          <details>
            <summary>
              <FileText /> Install the Windows app
            </summary>
            <p>
              With Git and 64-bit Python 3.13 installed, run these commands in
              PowerShell. The app starts in dry run.
            </p>
            <pre>
              {"git clone " +
                repo +
                ".git\ncd skypulse-ai\npy -3.13 -m venv .venv\n.\\.venv\\Scripts\\python -m pip install -r requirements-win.txt\n.\\.venv\\Scripts\\python -m skypulse"}
            </pre>
            <a href={repo + "#windows-quick-start"}>
              Full installation guide ↗
            </a>
          </details>
        </section>
        <footer>
          <span><PulseMark /> SkyPulse AI <span className="footer-separator">/</span> Built by Harish Vasamsetti</span> <a href={repo}>Explore source <ArrowUpRight /></a>
        </footer>
      </main>
    </>
  );
}
