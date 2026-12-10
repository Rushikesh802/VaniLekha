# VaniLekha

[![Python](https://img.shields.io/badge/Python-3.13+-3776AB?logo=python&logoColor=white)](https://www.python.org/)
[![FastAPI](https://img.shields.io/badge/FastAPI-009688?logo=fastapi&logoColor=white)](https://fastapi.tiangolo.com/)
[![LangGraph](https://img.shields.io/badge/LangGraph-Agent%20Workflow-blueviolet)](https://langchain-ai.github.io/langgraph/)
[![PostgreSQL](https://img.shields.io/badge/PostgreSQL-Supabase-4169E1?logo=postgresql&logoColor=white)](https://supabase.com/)
[![License](https://img.shields.io/badge/license-TBD-lightgrey)](#license)

**VaniLekha** is an AI-assisted agricultural work-recording application. It provides a FastAPI service backed by LangGraph and LLM providers, designed to turn conversational input into structured farm-work records.

> Status: The conversational agent, work-record persistence, and WhatsApp invoice delivery are implemented.

---

## Table of contents

- [Overview](#overview)
- [Key capabilities](#key-capabilities)
- [How it works](#how-it-works)
- [Tech stack](#tech-stack)
- [Project structure](#project-structure)
- [Getting started](#getting-started)
- [Environment variables](#environment-variables)
- [Running the API](#running-the-api)
- [API reference](#api-reference)
- [Database setup](#database-setup)
- [Development workflow](#development-workflow)
- [Security](#security)
- [Roadmap](#roadmap)
- [Contributing](#contributing)
- [License](#license)

## Overview

VaniLekha helps capture and manage agricultural service records in a guided, conversational workflow. A user can describe work such as rotavation, cultivation, ploughing, seeding, nagarti, or khudwa-cutting; the agent extracts the relevant details and asks for missing or editable values before confirmation.

The current implementation supports:

- Intent classification for new work, queries, and general conversation
- Structured extraction of farmer and work details
- Missing-field detection
- Human confirmation and edit/reject actions
- Thread-based conversation state using LangGraph checkpointing
- PostgreSQL/Supabase data models for customers and work records

## Key capabilities

- **Conversational input** — Accept natural-language descriptions of farm work.
- **Structured extraction** — Convert unstructured text into typed Pydantic fields.
- **Validation loop** — Identify missing fields and resume the workflow when users provide them.
- **Confirmation workflow** — Require approval before saving a record.
- **Editable state** — Users can update extracted values before confirmation.
- **Threaded sessions** — Preserve in-memory state per `thread_id`.
- **Typed database entities** — Model customers and work records with SQLAlchemy.
- **Customer-aware records** — Match customers by name and village, then attach each confirmed job to that customer.

## How it works

```text
Client
  │
  ▼
POST /call_agent
  │
  ▼
FastAPI
  │
  ▼
Chat service
  │
  ▼
LangGraph StateGraph
  ├── Intent classification
  ├── Add-work extraction
  ├── Missing-field validation
  ├── Human confirmation
  ├── General response
  └── Query response
```

The agent uses LangGraph interrupts to pause the workflow when it needs missing fields, edits, or confirmation. A message sent with the same `thread_id` resumes the appropriate step.

## Tech stack

| Area | Technology |
| --- | --- |
| Language | Python 3.13+ |
| API | FastAPI, Uvicorn |
| Agent framework | LangGraph |
| LLM orchestration | LangChain |
| Model providers | Groq, Cohere |
| Validation | Pydantic |
| Database | PostgreSQL on Supabase |
| ORM | SQLAlchemy |
| Migrations | Alembic |
| Package and environment management | uv |

## Project structure

```text
VaniLekha/
├── src/vanilekha/
│   ├── agent/
│   │   ├── graph.py          # LangGraph workflow and routing
│   │   ├── state.py          # Shared conversation state
│   │   ├── tools.py          # Intent and general-response nodes
│   │   ├── work_manager.py   # Extraction, validation, and confirmation
│   │   └── data_saver.py     # Record-return/saving node
│   ├── api/
│   │   ├── call_agent.py     # Main agent endpoint
│   │   ├── health.py         # Database health helper
│   │   └── table_creation.py # Table bootstrap utility
│   ├── database/
│   │   ├── connection.py     # SQLAlchemy and Supabase connection
│   │   ├── models.py         # Customer and WorkRecord entities
│   │   └── base.py           # Declarative base
│   ├── models/
│   │   └── chat_model.py     # Groq/Cohere model configuration
│   ├── schemas/
│   │   └── data_extraction.py # Structured work-record schema
│   ├── services/
│   │   └── chat_service.py   # Thread-aware agent invocation
│   └── main.py               # FastAPI application entry point
├── migrations/               # Alembic migrations
├── alembic.ini
├── pyproject.toml
└── uv.lock
```

## Getting started

### Prerequisites

- Python 3.13 or newer
- [uv](https://docs.astral.sh/uv/)
- A Groq API key
- A Cohere API key
- A PostgreSQL/Supabase database password

### 1. Clone the repository

```bash
git clone https://github.com/Rushikesh802/VaniLekha.git
cd VaniLekha
```

### 2. Install dependencies

```bash
uv sync
```

### 3. Configure environment variables

Copy `.env.example` to `.env` in the repository root and fill in the values:

```dotenv
GROQ_API_KEY=replace_with_groq_api_key
COHERE_API_KEY=replace_with_cohere_api_key
DATABASE_URL=replace_with_supabase_postgres_connection_string
SUPABASE_URL=https://your-project.supabase.co
SUPABASE_SECRET_KEY=replace_with_supabase_secret_key
TWILIO_API_KEY=replace_with_twilio_api_key
TWILIO_API_SECRET=replace_with_twilio_api_secret
TWILIO_ACCOUNT_SID=replace_with_twilio_account_sid
TWILIO_WHATSAPP_NUMBER=whatsapp:+14155238886
TWILIO_WORK_CONFIRMATION_SID=replace_with_work_confirmation_content_sid
TWILIO_INVOICE_CONFIRMATION_SID=replace_with_invoice_confirmation_content_sid
```

Get `DATABASE_URL` from your Supabase project's **Connect** dialog. Use the PostgreSQL connection string (not the Supabase API URL or publishable key), and keep any SSL options provided in the URI. The connection string is loaded when the application starts; the database must be reachable and allow the app to create the customer, work-record, and LangGraph checkpoint tables. Confirmed work records are saved to the Supabase PostgreSQL database configured by `DATABASE_URL`.

In Supabase Storage, create a **private** bucket named `invoices`. Set `SUPABASE_URL` to the project's API URL and `SUPABASE_SECRET_KEY` to its server-side secret key. The app uploads approved invoices to this bucket and gives Twilio a signed URL that expires after one hour. Never expose the secret key to clients or commit it to source control. Set `TWILIO_WHATSAPP_NUMBER` to the business's WhatsApp-enabled Twilio number (for example, `whatsapp:+14155238886`). Approved invoices are sent to the WhatsApp number that requested the invoice.

Twilio sends the invoice as a WhatsApp media message after approval. For WhatsApp's 24-hour customer-service window, the recipient should have messaged the business within the previous 24 hours; otherwise, configure and use an approved WhatsApp template for invoice delivery.

### 4. Start the API

```bash
uv run uvicorn vanilekha.main:app --reload
```

Open the interactive documentation at:

- Swagger UI: <http://127.0.0.1:8000/docs>
- ReDoc: <http://127.0.0.1:8000/redoc>

## Environment variables

| Variable | Required | Purpose |
| --- | --- | --- |
| `GROQ_API_KEY` | Yes | Authenticates the Groq chat model |
| `COHERE_API_KEY` | Yes | Authenticates the Cohere structured-output models |
| `DATABASE_URL` | Yes | Supabase PostgreSQL connection string used for LangGraph checkpoints |
| `SUPABASE_URL` | When sending invoice PDFs | Supabase project API URL |
| `SUPABASE_SECRET_KEY` | When sending invoice PDFs | Server-side key used to upload to the private Storage bucket |
| `TWILIO_API_KEY` | Yes | Authenticates the Twilio REST client |
| `TWILIO_API_SECRET` | Yes | Secret for the Twilio API key |
| `TWILIO_ACCOUNT_SID` | Yes | Twilio account associated with the API key |
| `TWILIO_WHATSAPP_NUMBER` | When sending invoice PDFs | WhatsApp-enabled Twilio number used as the sender |
| `TWILIO_WORK_CONFIRMATION_SID` | Yes | Twilio Content Template SID for confirming farm-work records |
| `TWILIO_INVOICE_CONFIRMATION_SID` | Yes | Twilio Content Template SID for confirming invoice creation |

Do not commit `.env` or API credentials to source control.

## Running the API

### Development server

```bash
uv run uvicorn vanilekha.main:app --reload --host 0.0.0.0 --port 8000
```

### Production-style server

```bash
uv run uvicorn vanilekha.main:app --host 0.0.0.0 --port 8000
```

### Run with Docker

Docker runs the API on Linux and installs the native libraries WeasyPrint needs,
so MSYS2 is not required inside the container. Docker Compose passes settings
from the root `.env` file and stores generated PDFs in the local `invoices/`
directory. Keep `invoices/` as a directory; if a file with that name already
exists, rename or remove it before starting the API.

After creating `.env` with the required settings, build and start the API:

```bash
docker compose up --build
```

Open <http://localhost:8000/docs> to check the API. Stop it with `Ctrl+C`, or
run `docker compose down`. Keep `.env` out of source control and configure
secrets in your hosting provider when deploying.

## API reference

### Root

```http
GET /
```

Returns a simple service message.

**Response**

```text
"hello"
```

### Invoke the agent

```http
POST /call_agent
```

**Query parameters**

| Parameter | Type | Required | Default | Description |
| --- | --- | --- | --- | --- |
| `query` | string | Yes | — | User message or conversation reply |
| `thread_id` | string | No | `14` | Conversation/checkpoint identifier |

**Example**

```bash
curl -X POST "http://127.0.0.1:8000/call_agent" \
  --get \
  --data-urlencode "thread_id=farmer-1001" \
  --data-urlencode "query=Ramesh did rotavator work on 2.5 acres in Shivpur"
```

Use the same `thread_id` while answering missing-field prompts or choosing a confirmation action.

**Confirmation example**

```bash
curl -X POST "http://127.0.0.1:8000/call_agent" \
  --get \
  --data-urlencode "thread_id=farmer-1001" \
  --data-urlencode "query=approve"
```

The returned LangGraph state may include extracted record data and workflow metadata. If an interrupt is active, send the next user reply or an action such as `approve`, `edit`, or `reject` using the same thread.

## Database setup

The SQLAlchemy entities are defined for:

- `customers`
- `work_records`

`WorkRecord` includes work type, date, area, optional total amount, amount paid, notes, and a computed balance. Confirmed work is added as a new `work_records` row; the customer is matched case-insensitively by name and village or created if no match exists. Work date defaults to the current date. `Customer` includes name, phone, village, and a relationship to associated work records.

The app creates the customer and work-record tables during startup. You can also create them manually with:

```bash
uv run python -m vanilekha.api.table_creation
```

For an existing PostgreSQL database where `work_records.total_amount` is still `NOT NULL`, make it nullable once before saving records without an amount:

```sql
ALTER TABLE work_records ALTER COLUMN total_amount DROP NOT NULL;
```

Alembic configuration exists under `migrations/`. When migrations are wired to the same database configuration, run:

```bash
uv run alembic upgrade head
```

> The current Alembic environment contains a placeholder `sqlalchemy.url` and `target_metadata = None`; configure it against the application's SQLAlchemy models before relying on autogenerated migrations.

## Development workflow

Package and run commands through `uv`:

```bash
uv sync
uv run uvicorn vanilekha.main:app --reload
uv run python -m compileall src
```

Before opening a pull request:

1. Reproduce the workflow through `/docs` or `/call_agent`.
2. Test new and existing conversations with separate `thread_id` values.
3. Verify structured extraction and required-field prompts.
4. Do not expose credentials in logs or commits.
5. Add focused tests for agent routing or extraction logic.

## Security

- Keep provider and database secrets in `.env`.
- Keep `SUPABASE_SECRET_KEY` server-side; it has privileged access to the project.
- Add `.env` to `.gitignore` if it is not already ignored.
- Rotate credentials immediately if they have been committed or exposed.
- Do not place API keys in FastAPI query parameters or browser-facing code.
- Restrict database access with least-privilege credentials.
- Validate and sanitize external inputs before persistent storage.
- Add authentication and authorization before exposing the API publicly.

## Roadmap

- [x] Persist confirmed records in PostgreSQL
- [x] Link work records to customers
- [ ] Register health and table-management routers in the application
- [ ] Add Alembic autogeneration using SQLAlchemy metadata
- [ ] Add automated unit and integration tests
- [ ] Add API authentication
- [ ] Add persistent LangGraph checkpoints
- [x] Integrate WhatsApp invoice delivery
- [ ] Add webhooks and retry handling
- [ ] Add Docker and deployment configuration
- [ ] Add observability, tracing, and structured logging

## Contributing

Contributions are welcome.

1. Fork the repository.
2. Create a focused branch.
3. Implement and document your change.
4. Run formatting and available checks.
5. Open a pull request with the problem, solution, and test evidence.

## License

A license has not yet been added to this repository. Add one before distributing or deploying VaniLekha outside its current development context.
