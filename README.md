# VaniLekha

**A WhatsApp assistant that keeps a tractor owner's work ledger.**

[![Python](https://img.shields.io/badge/Python-3.13+-3776AB?logo=python&logoColor=white)](https://www.python.org/)
[![FastAPI](https://img.shields.io/badge/FastAPI-009688?logo=fastapi&logoColor=white)](https://fastapi.tiangolo.com/)
[![LangGraph](https://img.shields.io/badge/LangGraph-Agent%20Workflow-blueviolet)](https://langchain-ai.github.io/langgraph/)
[![LangSmith](https://img.shields.io/badge/LangSmith-Tracing-1C3C3C)](https://smith.langchain.com/)
[![PostgreSQL](https://img.shields.io/badge/PostgreSQL-Supabase-4169E1?logo=postgresql&logoColor=white)](https://supabase.com/)
[![Docker](https://img.shields.io/badge/Docker-Compose-2496ED?logo=docker&logoColor=white)](https://docs.docker.com/compose/)

## Problem

My father does tractor work on other farmers' fields. Many farmers don't pay immediately; they pay after the work is done or some days later. So he writes each farmer's name, work and rent by hand in a notebook.

A notebook is slow to search, easy to lose or damage, and adding up one farmer's work means going through the pages by hand.

## Solution

VaniLekha replaces the notebook with a WhatsApp chat, an app he can message in plain language.

1. **Send** the work details as a message.
2. **Check** the proposed record, then approve, edit or reject it.
3. **Ask** for a farmer by name and village.
4. **Receive** a PDF summary of that farmer's saved work.

> **Current limitation:** the chat records work details and acreage, but does not yet collect charges or payments. PDF money totals are available only if amounts are added to the database separately.

## Features

- Detects three intents: new work, invoice request and general chat
- Extracts farmer name, phone, village, work type, acreage and notes from natural language
- Asks for missing details before saving
- Human approval step: approve, edit or reject each record
- Matches customers by name and village
- Generates PDFs, stores them in a private bucket and returns a one-hour signed URL
- Sends the PDF as media on WhatsApp
- Resumes conversations with a LangGraph PostgreSQL checkpointer

**Supported work types:** rotavator, cultivator, plough, seeder, nagarti, khudwa cutter

## Architecture

```mermaid
flowchart TD
    U[WhatsApp via Twilio / API client] --> F[FastAPI]
    F --> A[LangGraph agent]
    A -->|new work| C[Confirm: approve / edit / reject]
    C --> DB[(PostgreSQL)]
    A -->|invoice request| L[Look up farmer]
    L --> DB
    L --> P[PDF with WeasyPrint]
    P --> S[Supabase Storage]
    A -->|general| G[General reply]
    A -. traces .-> LS[LangSmith]
```

The agent pauses when it needs details or a decision, and continues on the next message in the same thread.

## Tech stack

| Area | Technology |
| --- | --- |
| Language | Python 3.13+ |
| API | FastAPI, Uvicorn |
| Agent workflow | LangGraph |
| Language models | Groq (`gpt-oss-120b`), Cohere (`command-a-plus-05-2026`) |
| Observability | LangSmith |
| Database | PostgreSQL, SQLAlchemy |
| Messaging | Twilio WhatsApp |
| PDF and storage | WeasyPrint, Supabase Storage |
| Packaging and deployment | uv, Docker Compose |

## Quick start (Docker)

You need Docker, plus the accounts listed under [Configuration](#configuration).

```bash
git clone https://github.com/Rushikesh802/VaniLekha.git
cd VaniLekha
# create .env (see Configuration)
docker compose up --build
```

Open <http://localhost:8000/docs>. Docker installs the Linux libraries that WeasyPrint needs. Stop with `Ctrl+C` or `docker compose down`.

### Run without Docker

Requires Python 3.13+, [uv](https://docs.astral.sh/uv/) and the WeasyPrint system libraries.

```bash
uv sync
uv run --env-file .env uvicorn vanilekha.main:app --reload
```

## Configuration

Create a `.env` file in the repository root. Never commit it.

```dotenv
# Models
GROQ_API_KEY=your_groq_api_key
COHERE_API_KEY=your_cohere_api_key

# Database
DATABASE_URL=your_postgresql_connection_string

# Twilio (required at startup)
TWILIO_ACCOUNT_SID=your_twilio_account_sid
TWILIO_API_KEY=your_twilio_api_key
TWILIO_API_SECRET=your_twilio_api_secret
# Twilio Content Template SIDs (required for confirmation messages)
TWILIO_WORK_CONFIRMATION_SID=your_work_confirmation_template_sid
TWILIO_INVOICE_CONFIRMATION_SID=your_invoice_confirmation_template_sid

# Supabase (required for invoice PDF upload)
SUPABASE_URL=https://your-project.supabase.co
SUPABASE_SECRET_KEY=your_supabase_server_side_secret_key

# LangSmith (optional)
LANGSMITH_TRACING=true
LANGSMITH_API_KEY=your_langsmith_api_key
LANGSMITH_PROJECT=vanilekha
```

- **Database:** if you use Supabase PostgreSQL, copy the connection string from the **Connect** dialog and keep its SSL options.
- **Storage:** create a **private** Supabase bucket named `invoices`. Supabase credentials are only required when generating a PDF.
- **Twilio:** `TWILIO_ACCOUNT_SID`, `TWILIO_API_KEY`, and `TWILIO_API_SECRET` are required at application startup because the module creates the Twilio REST client when the app loads. The template SIDs power the WhatsApp work and invoice confirmation buttons.

## Observability

With LangSmith tracing on, each agent run appears in your `vanilekha` project. Use it to check intent classification, inspect extracted fields, and find slow or failed model calls.

Traces can contain farmer names, phone numbers and villages. Set `LANGSMITH_TRACING=false` if that data should not leave your system through LangSmith.

## Usage

### WhatsApp

Set your public HTTPS URL for `POST /reply_whatsapp` as the inbound-message webhook in Twilio. The sender's phone number is used as the conversation thread ID. The endpoint acknowledges immediately, then sends the reply through the Twilio REST API.

### API

| Endpoint | Purpose |
| --- | --- |
| `GET /` | Returns `"hello"` |
| `POST /call_agent` | Sends a message to the agent |
| `POST /reply_whatsapp` | Twilio webhook (`From`, `To`, `MessageSid`, `Body`, `ButtonPayload`) |

`/call_agent` takes query parameters:

| Parameter | Required | Default | Description |
| --- | --- | --- | --- |
| `query` | Yes | — | Message or workflow reply |
| `thread_id` | No | `14` | Conversation identifier |

```bash
curl -X POST -G "http://127.0.0.1:8000/call_agent" \
  --data-urlencode "thread_id=farmer-1001" \
  --data-urlencode "query=Ramesh did rotavator work on 2.5 acres in Shivpur"
```

Reply with `approve`, `edit` or `reject` using the same `thread_id`. Always pass your own `thread_id`; otherwise requests share the default conversation. A confirmed invoice request returns `invoice_pdf_url`.

## Database

| Table | Stores |
| --- | --- |
| `customers` | Name, optional phone, village |
| `work_records` | Customer, work type, date, acreage, optional total amount, amount paid, notes |

Balance is computed from the amount fields when available. Approved entries use the current date.

Tables, including the LangGraph checkpoint tables, are created at startup, so the database role needs permission to create them. To create the application tables manually:

```bash
uv run --env-file .env python -m vanilekha.api.table_creation
```

## Project structure

```text
src/vanilekha/
├── agent/       # LangGraph workflows, work/invoice flows, PDF template
├── api/         # Agent API and Twilio WhatsApp webhook
├── core/        # Settings and application lifespan
├── database/    # SQLAlchemy models, connections, queries
├── models/      # Chat model configuration
├── schemas/     # Intent, work and customer schemas
├── services/    # Chat orchestration and invoice upload
└── main.py      # FastAPI app and routes
Dockerfile
compose.yaml
pyproject.toml
uv.lock
```

## Development

```bash
uv run python -m compileall src
```