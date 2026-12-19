# SkyPulse browser playground

A Next.js static export runs a TypeScript agent against a virtual desktop. There is no backend, API key, analytics, desktop permission or paid inference request. Vercel was unauthenticated, so the deployment target is GitHub Pages. No live model was authorized. The interface always identifies its simulated provider.

## Local use

From the repository root with Node 24 or newer, run in PowerShell

```powershell
cd web-demo
npm ci
npm run dev
```

Open http://localhost:3000 in Chrome. Hold the mic while speaking, allow the browser prompt and release to finalize. If permission interrupts the first attempt, press again. Web Speech recognition depends on browser support, network access and the user's language settings. This app requests en-IN. The browser may process audio remotely. Use only demo phrases. Typed input and scenario controls work without a microphone.

### Release checks

```powershell
npm run typecheck
npm run lint
npm test
$env:DEMO_BASE_PATH = '/skypulse-ai'
npm run build
npm run test:browser
```

The browser suite requires installed Google Chrome. It serves only out/ on loopback. Set DEMO_URL to a deployed URL including its trailing slash to exercise that deployment instead. Tests reset state with page navigation. They cover sandbox mutations, Escape, replacement, stale layout, unsupported and denied recognition. Fixtures exercise callback handling separately from actual browser permissions. No speech accuracy claim is made.

## Implementation boundaries

|Capability|Browser|Windows|
|---|---|---|
|Perception|Read rendered button order and layout revision|Pillow captures the lab ROI and hashes pixels|
|Speech|Web Speech API, partial display and final submission|Local Vosk, PTT or VAD|
|Scheduling|One current AbortController, an intent revision and final synchronous validation|asyncio scheduler, task cancellation and versioned state|
|Actions|Allowlisted virtual buttons, bounded editor and scroll list|Targeted Windows input|
|Reasoning|Local command parser with asynchronous mock delay|Local fast path, pixel mock or optional Gemini|
|Evidence|Imports the published sanitized JSON at build time|Separate native benchmark harness|

The web implementation ports the revision and cancellation rules. It imports no Python runtime code. Changing a layout invalidates pending actions even if the old order is restored. A rejected plan requires a new instruction. Stop blocks subsequent commands until Resume. Previously dispatched steps remain visible. The leftmost command reads the current sandbox layout, not a model response.

The default delay is 350 ms. Interrupt, Stale layout and Stop start a five-second demonstration window. A second step waits 260 ms and rechecks its revision. Browser latency is measured with performance.now() from intent submission to first accepted dispatch, including simulated delay. Speech recognition time is excluded. Latest, nearest-rank P50 and P95 use up to 100 accepted samples. Manual clicks do not count as agent dispatches. History retains 20 events. Refresh clears the session.

## Hosting

The Web demo workflow builds from a repository checkout, including benchmarks/human-fast/summary.json and benchmarks/gemini-visual/summary.json, and publishes only web-demo/out to Pages. The Pages base path is /skypulse-ai. Leave DEMO_BASE_PATH unset for domain-root builds. For optional Vercel hosting authenticate with `npx vercel login`, import the repository, select web-demo as Root Directory and include files outside that root so the shared JSON is available. Never upload a local workspace with private voice sessions or .env files.
