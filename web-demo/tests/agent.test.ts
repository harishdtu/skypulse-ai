import { test } from "node:test";
import assert from "node:assert/strict";
import { Agent, plan, type Layout, type Action } from "../lib/agent";
import { Voice } from "../lib/speech";

const layout: Layout = { epoch: 0, order: ["blue", "green", "next"] };
function fixture() {
  let current = layout;
  const log: Action[] = [];
  const gates: { finish: () => void; signal: AbortSignal }[] = [];
  const agent = new Agent(
    {
      read: () => current,
      dispatch: (a) => {
        log.push(a);
        return true;
      },
    },
    (_, signal) =>
      new Promise((resolve) => gates.push({ finish: resolve, signal })),
  );
  return {
    agent,
    gates,
    log,
    move: () => {
      current = {
        epoch: current.epoch + 1,
        order: [...current.order].reverse(),
      };
    },
  };
}
test("spoken forms use the allowlist and current button order", () => {
  for (const [input, result] of Object.entries({
    "Click the green button.": ["green"],
    "Click the blue button": ["blue"],
    "Scroll up": ["up"],
    "Scroll down": ["down"],
    "Type hello": ["type"],
    "Click next and type hello": ["next", "type"],
    "Actually, click green instead.": ["green"],
    "Click the leftmost button": ["blue"],
    "Click the button": "clarify",
    "type my password": "unknown",
    "click green and pay": "unknown",
  }))
    assert.deepEqual(plan(input, layout), result);
});
test("late inference cannot dispatch over a newer revision", async () => {
  const { agent, gates, log } = fixture();
  const first = agent.submit("click blue");
  const second = agent.submit("click green");
  assert.ok(gates[0].signal.aborted);
  gates[1].finish();
  await second;
  gates[0].finish();
  await first;
  assert.deepEqual(log, ["green"]);
  assert.equal(agent.get().cancelled, 1);
});
test("layout changes and changes back still invalidate a pending action", async () => {
  const { agent, gates, move, log } = fixture();
  const p = agent.submit("click the leftmost button");
  move();
  move();
  gates[0].finish();
  await p;
  assert.equal(agent.get().stale, 1);
  assert.equal(log.length, 0);
  move();
  const q = agent.submit("click the leftmost button");
  gates[1].finish();
  await q;
  assert.deepEqual(log, ["next"]);
});
test("clarification has no dispatch or latency sample", async () => {
  const { agent, gates, log } = fixture();
  const p = agent.submit("click the button");
  gates[0].finish();
  await p;
  assert.equal(agent.get().phase, "Clarify");
  assert.deepEqual(log, []);
  assert.deepEqual(agent.get().samples, []);
});
test("stop cancels only remaining steps and locks further input until resume", async () => {
  const { agent, gates, log } = fixture();
  const p = agent.submit("click next and type hello");
  gates[0].finish();
  await Promise.resolve();
  await agent.submit("Stop.");
  gates[1].finish();
  await p;
  await agent.submit("click blue");
  assert.equal(agent.get().phase, "Stopped");
  assert.deepEqual(log, ["next"]);
  agent.resume();
  assert.equal(agent.get().phase, "Ready");
});
test("expired proposals and missing controls never count as actions", async () => {
  let now = 0;
  const a = new Agent(
    {
      read: () => layout,
      dispatch: () => {
        throw Error("expired");
      },
    },
    async () => {
      now += 6000;
    },
    () => now,
  );
  await a.submit("click blue");
  assert.match(a.get().notice, /Expired/);
  const b = new Agent(
    { read: () => layout, dispatch: () => false },
    async () => {},
  );
  await b.submit("click blue");
  assert.equal(b.get().actions, 0);
});
test("aborting a real timer settles without an action", async () => {
  const a = new Agent({ read: () => layout, dispatch: () => true });
  const p = a.submit("type hello", 5000);
  a.listen();
  await p;
  assert.equal(a.get().phase, "Listening");
  assert.equal(a.get().actions, 0);
});
test("speech partial and late results cannot commit", () => {
  const finals: string[] = [];
  const voice = new Voice(
    () => {},
    (t) => finals.push(t),
    () => {},
  );
  class Fake {
    lang = "";
    continuous = false;
    interimResults = false;
    start() {}
    stop() {}
    abort() {}
    onresult!: (e: {
      results: ArrayLike<{ 0: { transcript: string }; isFinal: boolean }>;
    }) => void;
    onerror!: (e: { error: string }) => void;
    onend!: () => void;
    constructor() {
      instances.push(this);
    }
  }
  const instances: Fake[] = [];
  voice.start(Fake);
  const speech = instances[0];
  speech.onresult({
    results: [{ 0: { transcript: "click" }, isFinal: false }],
  });
  assert.equal(finals.length, 0);
  voice.cancel();
  speech.onresult({
    results: [{ 0: { transcript: "click blue" }, isFinal: true }],
  });
  speech.onend();
  assert.deepEqual(finals, []);
});
