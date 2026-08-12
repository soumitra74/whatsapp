# Chat History Calendar — Design

**Date:** 2026-08-11  
**Status:** Approved (implement immediately)  
**Scope:** Browse personal WhatsApp history via GitHub-style heatmap + hourly day view.

## Goals

1. New History page with a multi-year GitHub-style contribution heatmap of **my** messages.
2. Click a day → navigate to an hourly view of those messages with ±N context.
3. Overlapping ±N windows merge into one continuous thread; my messages highlighted; each bubble labeled with chat.
4. Infinite scroll: continuous year ribbons on `/history`; adjacent active days on the day page.
5. `HISTORY_CONTEXT_N` in `.env` controls ±N (default 5).

## Non-goals

- Editing or searching messages
- Showing days where I did not post
- Sending history to the Ollama playground model

## Architecture

```text
Browser
  ├── GET /history              → heatmap (year chips + stacked year ribbons)
  ├── GET /history/{YYYY-MM-DD} → hourly threads + infinite day scroll
  ├── GET /api/history/calendar → day counts + years + max
  └── GET /api/history/day/{date} → merged threads, prev/next active dates

FastAPI
  └── HistoryStore (in-memory from messages.jsonl + speakers.yaml + chats.yaml)
```

## Display rules

- “Me” = names in `configs/speakers.yaml` → `me` (plus aliases mapping to me).
- Calendar cells: intensity by count of my messages that day (5 GitHub-like levels).
- Day view: for each of my messages on that day, take ±N neighbors in the global chronological message list; merge overlapping ranges; render chronologically grouped by hour.
- Context messages from other calendar days may appear inside a day’s thread when they fall in ±N.

## Infinite scroll

- **Ribbon:** All years rendered as stacked contribution grids; page scrolls vertically; year chips `scrollIntoView`.
- **Day page:** Sentinel elements load previous/next **active** day (a day with ≥1 of my messages) via the same day API; prepend/append sections.

## Config

| Env | Default | Meaning |
|-----|---------|---------|
| `HISTORY_CONTEXT_N` | `5` | Neighbors before/after each of my messages |
| `MESSAGES_JSONL_PATH` | `data/processed/messages.jsonl` | Override for tests |
| `SPEAKERS_CONFIG_PATH` | `configs/speakers.yaml` | Override for tests |

## Tech stack

Same as style playground: FastAPI + Jinja + thin JS/CSS. No React.
