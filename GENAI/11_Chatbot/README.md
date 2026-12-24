# 11 — Chatbot

A chatbot with two kinds of memory, so you can feel the difference between them:

- **trim** — keep the newest turns that fit the token budget, drop the rest. Free
  and instant, but the bot genuinely forgets.
- **summary** *(default)* — keep the newest turns verbatim and fold everything
  older into a short running summary. The bot still knows your name twenty turns
  later; the price is one extra model call whenever the chat outgrows the budget.

Both are live. Switch between them in the sidebar and watch the memory panel.

## Running it

Two terminals.

```bash
# backend -> http://127.0.0.1:8000  (docs at /docs)
pip install -r requirements.txt
uvicorn app.main:app --reload

# frontend -> http://localhost:3000
cd frontend
npm install
npm run dev
```

`LLM_API_KEY` goes in `.env` next to this README. Open **localhost:3000**, not
:8000 — the UI proxies `/api/*` to the backend, so the browser only ever talks to
one origin and CORS never enters the picture.

Tests: `pytest` (no API key or database needed — the budgeting logic is pure).

## Backend layout

Each layer only knows the one below it, which is what keeps the LLM calls out of
the HTTP code and the SQL out of everything.

```
app/
├── main.py                     app factory: middleware, routers, startup
├── core/
│   ├── config.py               every setting, read from .env once
│   └── prompts.py              the prompt text, kept out of the logic
├── models/                     domain entities: what the app reasons about
│   ├── message.py              Message — one stored turn (frozen)
│   ├── summary.py              Summary — a conversation's rolling memory
│   └── conversation.py         Conversation — a thread, for the sidebar
├── schemas/
│   └── chat.py                 the HTTP contract (pydantic, validated at the edge)
├── repositories/               ALL the SQL. Nothing above here writes a query.
│   ├── message_repository.py
│   └── summary_repository.py
├── services/                   the actual behaviour
│   ├── token_service.py        counting, trim(), split_by_tokens() — pure
│   ├── llm_service.py          the OpenAI/Groq clients
│   ├── summarizer_service.py   turns old turns into notes
│   ├── context_service.py      picks a strategy, assembles what the model sees
│   └── chat_service.py         the use cases: send, stream, history, delete
├── controllers/                HTTP only: parse, delegate, shape the response
│   ├── chat_controller.py
│   └── conversation_controller.py
└── db/
    ├── schema.py               CREATE TABLE + migrations
    └── connection.py           opening the file, init on startup
```

`models/` vs `schemas/` is the distinction worth keeping: models are what the
database deals in, schemas are what the browser deals in, and they drift apart —
a stored `Message` carries a token count the UI has no use for, and a
`ChatRequest` carries a strategy that is never stored.

### API

| Method | Path | |
|---|---|---|
| `POST` | `/api/chat` | send a turn, wait for the whole answer |
| `POST` | `/api/chat/stream` | send a turn, stream the answer (SSE) |
| `GET` | `/api/chat/{id}` | the full history |
| `GET` | `/api/chat/{id}/summary` | what the bot remembers |
| `GET` | `/api/conversations` | the sidebar list |
| `POST` | `/api/conversations` | the id a new thread should use |
| `DELETE` | `/api/conversations/{id}` | delete a thread and its notes |
| `GET` | `/api/health` | |

## Frontend layout

```
frontend/
├── app/
│   ├── page.tsx                the shell; wires the hook to the components
│   ├── layout.tsx
│   └── globals.css
├── components/                 presentational: props in, events out
│   ├── Sidebar.tsx             conversation list
│   ├── ChatWindow.tsx          the scrolling transcript
│   ├── MessageBubble.tsx
│   ├── Composer.tsx            textarea, Enter to send
│   ├── SettingsPanel.tsx       strategy + token budget
│   └── MemoryPanel.tsx         the live summary
├── hooks/
│   └── useChat.ts              ALL the state and orchestration
├── lib/
│   ├── api.ts                  every fetch; returns data, touches no DOM
│   ├── stream.ts               the SSE reader
│   └── types.ts                mirrors app/schemas/chat.py
└── next.config.ts              proxies /api/* to FastAPI
```

### Two things worth knowing

**`EventSource` cannot be used here.** It is GET-only and cannot send a body,
and `/api/chat/stream` is a POST carrying JSON. So `lib/stream.ts` reads the
response with `fetch` + a `ReadableStream` reader and parses the SSE framing by
hand — events split on a blank line, `event:` names the type, `data:` holds JSON.
Chunks arrive on no particular boundary, which is what the buffer is for.

**The `done` event carries the full answer**, so the UI *replaces* the
accumulated text with it rather than appending — append and the reply renders
twice.

## Seeing the memory work

Drag the budget down to ~20 tokens, tell the bot something about yourself, send
two or three more turns, then ask it to repeat the first thing. On **summary**
it still knows; on **trim** it does not. The memory panel shows the notes being
written as the older turns scroll out.

Note the free Groq tier allows 8000 tokens/minute. Summarizing adds a model call
each time the budget overflows, so a long session will hit a 429 sooner than
trimming will.
