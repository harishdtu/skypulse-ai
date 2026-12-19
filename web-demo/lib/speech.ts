// Web Speech is a browser capability, not a server-side transcription service.
interface Recognition {
  lang: string;
  interimResults: boolean;
  continuous: boolean;
  onresult: (e: {
    results: ArrayLike<{ isFinal: boolean; 0: { transcript: string } }>;
  }) => void;
  onerror: (e: { error: string }) => void;
  onend: () => void;
  start(): void;
  stop(): void;
  abort(): void;
}
type Factory = new () => Recognition;
export function engine() {
  const w = window as Window & {
    SpeechRecognition?: Factory;
    webkitSpeechRecognition?: Factory;
  };
  return w.SpeechRecognition || w.webkitSpeechRecognition;
}
export function reason(code: string) {
  switch (code) {
    case "not-allowed":
    case "service-not-allowed":
      return "Microphone or speech service blocked. Allow it in site settings or type below.";
    case "audio-capture":
      return "No microphone input. Check the selected microphone or type below.";
    case "network":
      return "Speech service unavailable. Check your connection or type below.";
    case "no-speech":
      return "No speech detected. Hold while speaking or type below.";
    default:
      return "Speech recognition unavailable. Type a command instead.";
  }
}
export class Voice {
  private active?: Recognition;
  private timer?: ReturnType<typeof setTimeout>;
  constructor(
    private interim: (s: string) => void,
    private final: (s: string) => void,
    private fail: (s: string) => void,
  ) {}
  start(Ctor: Factory) {
    if (this.active) return;
    try {
      const r = (this.active = new Ctor());
      let complete = "";
      r.lang = "en-IN";
      r.interimResults = true;
      r.continuous = false;
      r.onresult = (event) => {
        if (this.active !== r) return;
        const chunks = Array.from(event.results);
        complete = chunks
          .filter((x) => x.isFinal)
          .map((x) => x[0].transcript)
          .join(" ")
          .trim();
        this.interim(chunks.map((x) => x[0].transcript).join(" "));
      };
      r.onerror = (event) => {
        if (this.active === r) {
          this.cancel();
          this.fail(reason(event.error));
        }
      };
      r.onend = () => {
        if (this.active !== r) return;
        this.active = undefined;
        clearTimeout(this.timer);
        if (complete) this.final(complete);
        else this.fail(reason("no-speech"));
      };
      this.timer = setTimeout(() => {
        this.cancel();
        this.fail(reason("no-speech"));
      }, 20000);
      r.start();
    } catch {
      this.cancel();
      this.fail(reason("start"));
    }
  }
  release() {
    try {
      this.active?.stop();
    } catch {
      this.cancel();
      this.fail(reason("stop"));
    }
  }
  cancel() {
    const r = this.active;
    this.active = undefined;
    clearTimeout(this.timer);
    try {
      r?.abort();
    } catch {
      /* already closed by browser */
    }
  }
}
