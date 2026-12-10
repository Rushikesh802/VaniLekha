# VaniLekha

[![Python](https://img.shields.io/badge/Python-3.13+-3776AB?logo=python&logoColor=white)](https://www.python.org/)
[![FastAPI](https://img.shields.io/badge/FastAPI-009688?logo=fastapi&logoColor=white)](https://fastapi.tiangolo.com/)
[![LangGraph](https://img.shields.io/badge/LangGraph-Agent%20Workflow-blueviolet)](https://langchain-ai.github.io/langgraph/)
[![PostgreSQL](https://img.shields.io/badge/PostgreSQL-Supabase-4169E1?logo=postgresql&logoColor=white)](https://supabase.com/)

VaniLekha is a conversational agricultural work-recording service. Its FastAPI API and Twilio WhatsApp integration use a LangGraph agent to record farm work, look up a farmer's saved work, and generate PDF work summaries.

## Features

- Understands new-work entries, invoice requests, and general conversation.
- Extracts farmer name, phone, village, work type, acreage, and notes from natural language.
- Prompts for missing details and lets users edit, approve, or reject a proposed work record.
- Saves approved records in PostgreSQL, matching customers by name and village.
- Looks up saved work by farmer and village and, after confirmation, generates a PDF.
- Uploads PDFs to a private Supabase Storage bucket and returns a one-hour signed URL; WhatsApp conversations receive the PDF as media.
- Resumes conversations using a LangGraph PostgreSQL checkpointer.
- Supports work types: rotavator, cultivator, plough, seeder, nagarti, and khudwa cutter.

**Amounts and payments:** The current work-entry flow records work details and acreage, but does not collect charges or payments. PDF monetary totals are therefore unavailable unless amounts are populated separately in the database.

## How it works

```text
Client / Twilio WhatsApp
          |
          v
       FastAPI
          |
          v
    LangGraph agent
     |           |
Work record   Work lookup
     |           |
     v           v
 PostgreSQL   PDF generation
                  |
                  v
          Supabase Storage
```

The agent pauses when it needs details or a decision. For API conversations, use the same `thread_id` on each request; WhatsApp uses the sender's phone number as the thread ID.

## Technology

| Area | Technology |
| --- | --- |
| Language | Python 3.13+ |
| API | FastAPI, Uvicorn |
| Agent workflow | LangGraph |
| Language models | Groq (`gpt-oss-120b`), Cohere (`command-a-plus-05-2026`) |
| Database | PostgreSQL, SQLAlchemy |
| WhatsApp | Twilio |
| PDF and storage | WeasyPrint, Supabase Storage |
| Package management | uv |

## Project layout

```text
src/vanilekha/
├── agent/       # LangGraph workflows, work/invoice flows, PDF template
├── api/         # Agent API and Twilio WhatsApp webhook
├── core/        # Settings and application lifespan
├── database/    # SQLAlchemy models, connections, and queries
├── models/      # Chat model configuration
├── schemas/     # Intent, work, and customer schemas
├── services/    # Chat orchestration and invoice upload
└── main.py      # FastAPI app and registered routes
tests/           # Tests
Dockerfile
compose.yaml
pyproject.toml
uv.lock
```

## Getting started

### Prerequisites

- Python 3.13 or newer
- [uv](https://docs.astral.sh/uv/)
- Groq and Cohere API keys
- A PostgreSQL database URL
- Twilio API credentials
- Twilio Content Template SIDs for WhatsApp work and invoice confirmations
- Supabase project credentials and a private Storage bucket named `invoices` for PDF delivery

### Install

```bash
git clone https://github.com/Rushikesh802/VaniLekha.git
cd VaniLekha
uv sync
```

### Configure

Create a `.env` file in the repository root. Replace the placeholders with credentials; do not commit this file.

```dotenv
GROQ_API_KEY=your_groq_api_key
COHERE_API_KEY=your_cohere_api_key
DATABASE_URL=your_postgresql_connection_string

TWILIO_API_KEY=your_twilio_api_key
TWILIO_API_SECRET=your_twilio_api_secret
TWILIO_ACCOUNT_SID=your_twilio_account_sid
TWILIO_WORK_CONFIRMATION_SID=your_work_confirmation_template_sid
TWILIO_INVOICE_CONFIRMATION_SID=your_invoice_confirmation_template_sid

SUPABASE_URL=https://your-project.supabase.co
SUPABASE_SECRET_KEY=your_supabase_server_side_secret_key
```

The database URL, Twilio API credentials, and model-provider keys are required for normal application startup and use. The Twilio template SIDs are used for WhatsApp confirmation flows. Supabase settings are needed to generate and deliver PDFs. Use the PostgreSQL connection string from your Supabase project's **Connect** dialog if using Supabase PostgreSQL, retaining any SSL options it provides.

For PDF delivery, create a **private** Supabase Storage bucket named `invoices`. The Supabase server-side secret key must stay private.

### Run locally

```bash
uv run uvicorn vanilekha.main:app --reload
```

Open the interactive API docs at <http://127.0.0.1:8000/docs> or ReDoc at <http://127.0.0.1:8000/redoc>.

### Run with Docker Compose

Docker installs the Linux native libraries required by WeasyPrint. Compose reads settings from the root `.env` file.

```bash
docker compose up --build
```

Open <http://localhost:8000/docs>. Stop the service with `Ctrl+C` or `docker compose down`.

## API

### `GET /`

Returns the service response `"hello"`.

### `POST /call_agent`

Send a user message as query parameters:

| Parameter | Type | Required | Default | Description |
| --- | --- | --- | --- | --- |
| `query` | string | Yes | — | User message or workflow reply |
| `thread_id` | string | No | `14` | Conversation/checkpoint identifier |

Example:

```bash
curl -X POST "http://127.0.0.1:8000/call_agent" \
  --get \
  --data-urlencode "thread_id=farmer-1001" \
  --data-urlencode "query=Ramesh did rotavator work on 2.5 acres in Shivpur"
```

Continue the conversation with the same `thread_id` when responding to prompts. Confirmation replies include `approve`, `edit`, or `reject`. Provide a unique thread ID per conversation; if omitted, requests use the shared default ID `14`.

For an invoice request, the agent looks up the farmer by name and village. After confirmation, the response includes an `invoice_pdf_url` signed for one hour.

### `POST /reply_whatsapp`

Configure this as the inbound-message webhook for the Twilio WhatsApp sender. Twilio sends standard form fields including `From`, `To`, `MessageSid`, and `Body`; button replies can use `ButtonPayload`. The endpoint immediately acknowledges with TwiML, then processes the conversation and sends the reply using the Twilio REST API. Configure a publicly reachable HTTPS URL in Twilio.

## Database

The application uses two SQLAlchemy entities:

- `customers` stores a farmer's name, optional phone number, and village.
- `work_records` stores customer, work type, work date, acreage, optional total amount, amount paid, and notes. Balance is computed from the amount fields when available.

Approved work entries use the current date. The app creates the customer and work-record tables at startup. LangGraph's PostgreSQL checkpointer initializes its checkpoint tables at startup as well. The configured database role must be allowed to create these tables.

To create the application tables manually:

```bash
uv run python -m vanilekha.api.table_creation
```

## Development

Run a source syntax check with:

```bash
uv run python -m compileall src
```

Exercise the conversation and confirmation flows through `/docs` or `/call_agent`, using separate `thread_id` values for independent sessions.

## Security notes

- `.env` is ignored by Git. Never commit credentials or expose them in logs, query parameters, or client-side code.
- Restrict database credentials and keep `SUPABASE_SECRET_KEY` server-side.
- The API currently has no authentication, and the WhatsApp webhook does not validate Twilio request signatures. Do not expose these endpoints publicly until suitable authentication and Twilio signature validation are configured.
- Rotate credentials immediately if they have been exposed.

## Contributing

Contributions are welcome. Keep changes focused, document behavior changes, and include relevant test evidence in pull requests.

## License

This repository does not currently include a license. Add one before distributing VaniLekha.
