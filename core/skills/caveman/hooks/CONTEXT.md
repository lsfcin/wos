# hooks
> Claude Code lifecycle hooks for the caveman suite — activation, mode tracking, stats, statusline.

Standalone scripts (no facade; linked into `~/.claude/hooks` by `core/tools/wos/sync-global-skills`). New entrypoints must be added to `ENTRYPOINTS` **and** `~/.claude/settings.json`; helpers stay internal. Attribution: `core/skills/caveman/CONTEXT.md` · Wiring: `../SPECS.md`.

<!-- routing:start -->
## Routing

| File | API | Description |
|------|-----|-------------|
| `activate.js` | — | caveman — Claude Code SessionStart activation hook |
| `config.js` | `getConfigDir`, `getConfigPath`, `featureOff`, `getDefaultMode`, `readFlag` | caveman — shared configuration resolver, and the façade the hooks import |
| `flagfile.js` | `safeWriteFlag`, `readFlag`, `appendFlag`, `readHistory` | caveman — reads and writes of the mode flag and the lifetime history log |
| `jsconfig.json` | — | Type-checking settings for the caveman hooks — tells tsc these are CommonJS Node scripts. |
| `mode-tracker.js` | — | caveman — UserPromptSubmit hook to track which caveman mode is active |
| `safepath.js` | `debugLog`, `resolveSafeDir`, `isWritableTarget`, `prepareTarget`, `withFd` | caveman — symlink-safe path resolution shared by every flag-file writer |
| `stats-data.js` | `findRecentSession`, `parseSession`, `findCompressedPairs`, `summarizeCompressed`, `aggregateHistory` | caveman — collection: read session transcripts, the history log, and compressed |
| `stats-format.js` | `formatHistory`, `formatShare`, `savingsBlock`, `formatStats` | caveman — rendering: turn collected numbers into the three printed views. |
| `stats-pricing.js` | `priceForModel`, `formatUsd`, `deriveSavings`, `parseDuration`, `humanizeTokens` | caveman — savings math: compression ratios, model pricing, derived estimates |
| `stats.js` | `reportLifetime`, `recordSnapshot`, `main` | caveman stats — read the active Claude Code session log, print real token usage |
| `statusline.sh` | — | caveman — statusline badge script for Claude Code Reads the caveman mode flag file and outputs a colored badge. |
<!-- routing:end -->
