# FrostGuard 🚆
### Intelligent AI-Powered Train Connection Protection

**Know your connection risk before you miss your train.**

FrostGuard is an intelligent train connection protection system that helps railway passengers assess the risk of missing connecting trains using train schedules, live running information, transfer requirements, and data freshness.

Instead of relying only on scheduled arrival and departure times, FrostGuard considers train delays, interchange station information, transfer buffers, and the reliability of available updates to calculate a conservative connection margin.

It combines deterministic risk analysis with an AI-powered assistant built using **AWS Strands Agents** to provide explainable connection assessments and alternative train recommendations.

---

## The Problem

Passengers travelling with multiple trains often face uncertainty when their first train is delayed.

Traditional journey planning generally displays scheduled timings but does not adequately answer:

- Will I be able to catch my connecting train?
- How much transfer time will I actually have?
- Is the train information sufficiently recent to trust?
- What happens if the first train reaches the interchange station late?
- Which alternative trains can I take if my connection becomes unsafe?

FrostGuard addresses these problems through a connection-risk intelligence layer.

## Our Solution

FrostGuard evaluates the complete connection rather than simply comparing scheduled arrival and departure times.

It considers:

- First train arrival time.
- Connecting train departure time.
- Minimum required interchange time.
- Reported train delay.
- Live interchange station delay, when available.
- Data freshness and source reliability.
- Alternative train services when a connection is at risk.

The result is a structured risk assessment with a clear recommendation.

## Key Features

### 1. Intelligent Connection Risk Assessment

Calculates the available transfer margin and classifies connections into four risk levels:

| Risk level | Meaning |
|---|---|
| LOW | Connection is feasible |
| MODERATE | Connection has a limited safety margin |
| HIGH | Connection is at risk |
| CRITICAL | Connection is likely to be missed |

### 2. Live Train Tracking

Integrates with the RailRadar API to retrieve available train-running information, including:

- Train running status.
- Current reported location.
- Next halt.
- Train-wide delay.
- Interchange station delay.
- Tracking mode.
- Last update timestamp and data freshness.

FrostGuard distinguishes actual live tracking from static, scheduled, or stale information instead of presenting every API response as real-time data.

### 3. Data Freshness and Reliability Awareness

Train information becomes less useful when it is outdated.

FrostGuard incorporates update age and source reliability into its uncertainty calculation. When live tracking is unavailable, the system falls back to supplied delay and freshness values rather than inventing live information.

### 4. Alternative Train Recommendations

When a connection is at risk, FrostGuard searches for subsequent services using the NTES timetable integration.

Alternative services are filtered based on:

- Origin and destination.
- Actual estimated arrival time.
- Minimum interchange duration.
- Departure eligibility.
- Train operating schedules.

The system ranks eligible alternatives by departure time.

### 5. AI-Powered Travel Assistant

An AI assistant powered by AWS Strands Agents helps passengers understand their connection assessments.

It can:
- Explain why a connection is classified as risky.
- Interpret train-running information.
- Explain the effect of stale data.
- Summarize alternative train recommendations.
- Answer questions using the current journey context.

The AI assistant does not independently invent train schedules or calculate the authoritative risk score. Numerical assessments are produced by deterministic backend tools.

---

## System Architecture

```mermaid
flowchart TB
    U["Passenger"]
    FE["Next.js Frontend"]
    API["FastAPI Backend"]

    subgraph DATA["Railway Data Sources"]
        RR["RailRadar API"]
        NTES["NTES Timetable Integration"]
    end

    subgraph CORE["Core Intelligence Layer"]
        CE["Connection Risk Engine"]
        AE["Alternative Train Engine"]
        DS["Data Freshness and Reliability"]
    end

    subgraph AI["AI Agent Layer"]
        SA["AWS Strands Agents SDK"]
        OLL["Ollama - Qwen 2.5 1.5B"]
        TOOLS["Custom Python Tools"]
    end

    U --> FE
    FE --> API
    API --> RR
    API --> NTES
    API --> CE
    API --> AE
    API --> DS
    FE --> API
    API --> SA
    SA --> OLL
    SA --> TOOLS
    TOOLS --> CE
    TOOLS --> AE
    API --> FE
    FE --> U
```

### Architecture Components

**1. Frontend — Presentation Layer**

Built using Next.js, React, TypeScript, and Tailwind CSS.

Responsibilities:
- Journey and train information input.
- Train schedule lookup.
- Editable arrival and departure timings.
- Connection risk visualization.
- Live tracking information.
- Alternative service display.
- AI assistant interface.

**2. Backend — API Layer**

Built using Python and FastAPI.

Responsibilities:
- Exposes REST API endpoints.
- Validates journey information using Pydantic.
- Coordinates railway data retrieval.
- Invokes the connection and alternative engines.
- Provides structured responses to the frontend.
- Integrates the AI assistant.

**3. Connection Risk Engine**

A deterministic Python engine calculates the transfer margin and uncertainty buffer.

The calculation considers:

- Scheduled transfer gap.
- Minimum transfer requirement.
- Reported delay.
- Data update age.
- Source reliability.

The system calculates a nominal margin and a conservative margin after accounting for uncertainty.

This separation ensures that critical numerical risk calculations remain predictable and testable rather than being left to an LLM.

**4. Alternative Train Engine**

A dedicated service identifies eligible connecting trains.

It filters timetable candidates using journey constraints, checks departure and arrival eligibility, and ranks suitable alternatives.

**5. Railway Data Integration**

FrostGuard integrates two railway data sources:

- **RailRadar:** Train running status, tracking information, station-level updates, and schedule information.
- **NTES:** Timetable and alternative train service information.

The system distinguishes live tracking information from timetable data and communicates data limitations to passengers.

**6. AI Agent Layer**

The AI layer uses AWS Strands Agents SDK with a locally hosted Ollama model.

Custom tools expose backend capabilities to the agent:

- `analyze_train_connection`
- `find_alternative_trains`

The agent can invoke these tools to obtain structured results and explain them in natural language.

---

## AWS Technology Integration

### AWS Strands Agents SDK

FrostGuard uses **Strands Agents**, an open-source AI agent SDK introduced by AWS.

Strands provides a model-driven agent architecture in which the language model can reason about a request and invoke available tools to complete tasks.

In FrostGuard, Strands is responsible for orchestrating the AI assistant and its custom Python tools.

**How we use it:**

1. Define a specialized FrostGuard AI assistant.
2. Configure its system instructions and model.
3. Register custom Python tools for connection analysis and alternative train discovery.
4. Pass structured journey context to the agent.
5. Use tool results to generate passenger-friendly explanations.

Official resources:

- [Strands Agents Documentation](https://strandsagents.com/)
- [Strands Agents on GitHub](https://github.com/strands-agents)
- [AWS Open Source Blog — Introducing Strands Agents](https://aws.amazon.com/blogs/opensource/introducing-strands-agents-an-open-source-ai-agents-sdk/)

### Model Execution

The current implementation uses:

- **Ollama**
- **Qwen 2.5 1.5B Instruct**
- Strands Agents Ollama model integration

The model runs locally, avoiding the need for paid hosted LLM inference during development and demonstration.

The Strands model-provider abstraction also provides a path to integrate Amazon Bedrock models in a future cloud deployment.

### AWS Integration Scope

| Technology | Usage |
|---|---|
| AWS Strands Agents SDK | Implemented |
| Amazon Bedrock | Future integration possibility |
| AWS Lambda | Not currently deployed |
| Amazon S3 | Not currently used |
| Amazon DynamoDB | Not currently used |
| Amazon CloudWatch | Not currently configured |

The current implementation focuses on AWS's open-source agent technology while keeping inference local.

---

## Technology Stack

| Layer | Technologies |
|---|---|
| Frontend | Next.js, React, TypeScript |
| Styling | Tailwind CSS, Lucide React |
| Backend | Python, FastAPI |
| Validation | Pydantic |
| AI Agent Framework | AWS Strands Agents |
| LLM Runtime | Ollama |
| Language Model | Qwen 2.5 1.5B Instruct |
| Railway Data | RailRadar API, NTES integration |
| Testing | Pytest |
| Dependency Management | uv |

---

## Project Structure

```text
FrostGuard/
│
├── backend/
│   ├── app/
│   │   ├── api/
│   │   │   └── routes/
│   │   │       ├── agent.py
│   │   │       ├── connections.py
│   │   │       ├── scenarios.py
│   │   │       └── services.py
│   │   │
│   │   ├── core/
│   │   │   ├── connection_engine.py
│   │   │   └── alternative_engine.py
│   │   │
│   │   ├── data/
│   │   ├── models/
│   │   │   └── schemas.py
│   │   │
│   │   ├── services/
│   │   │   ├── agent.py
│   │   │   ├── ntes_service.py
│   │   │   ├── railradar_service.py
│   │   │   └── scenario.py
│   │   │
│   │   └── tools/
│   │       ├── connection_tool.py
│   │       └── alternative_tool.py
│   │
│   ├── tests/
│   ├── main.py
│   └── pyproject.toml
│
├── frontend/
│   ├── src/
│   │   └── app/
│   │       ├── page.tsx
│   │       ├── layout.tsx
│   │       └── globals.css
│   ├── package.json
│   └── tsconfig.json
│
├── docs/
├── .gitignore
└── README.md
```

---

## Getting Started

### Prerequisites

- Python 3.11+
- uv
- Node.js and npm
- Ollama
- Git
- RailRadar API credentials

### 1. Clone the Repository

```bash
git clone https://github.com/W-A-R-L-U/FrostGuard.git
cd FrostGuard
```

### 2. Backend Setup

```bash
cd backend
uv sync
```

Configure your backend environment variables in `backend/.env` using the variable names expected by the application.

Add your RailRadar API credentials.

Start the backend:

```bash
uv run uvicorn app.main:app --reload
```

Backend API:

```text
http://127.0.0.1:8000
```

API documentation:

```text
http://127.0.0.1:8000/docs
```

### 3. AI Model Setup

Install and start Ollama, then pull the configured model:

```bash
ollama pull qwen2.5:1.5b-instruct
```

Ensure Ollama is running locally before using the AI assistant.

### 4. Frontend Setup

Open another terminal:

```bash
cd frontend
npm install
```

Create `frontend/.env.local`:

```env
NEXT_PUBLIC_API_URL=http://127.0.0.1:8000
```

Start the frontend:

```bash
npm run dev
```

Open:

```text
http://localhost:3000
```

---

## Testing

The backend includes automated tests for the deterministic connection and alternative train engines.

Run:

```bash
cd backend
uv run pytest -v
```

---

## Design Principles

### Deterministic Decisions, AI-Powered Explanations

FrostGuard separates numerical decision-making from natural-language generation.

- The risk engine calculates connection feasibility.
- The alternative engine filters and ranks train services.
- The AI assistant explains structured results.

This reduces dependence on LLM-generated numerical claims and makes the core decision logic easier to test.

### Transparency About Railway Data

FrostGuard distinguishes between live tracking, scheduled information, and stale updates.

When live information is unavailable, the application uses fallback values and communicates the limitation rather than presenting unavailable information as real-time data.

### Extensible Architecture

The separation between the frontend, backend, railway data integrations, deterministic engines, and AI agent makes it possible to extend FrostGuard with additional railway data providers and cloud-hosted AI models.

---

## Future Scope

- Integrate Amazon Bedrock for managed foundation model inference.
- Deploy backend services using AWS Lambda or container-based infrastructure.
- Add persistent journey monitoring and notifications.
- Introduce proactive connection protection when delays change.
- Add more railway data providers.
- Improve alternative service ranking using passenger preferences.
- Introduce monitoring and observability through AWS CloudWatch.

---

## Hackathon Project

**Project:** FrostGuard — Intelligent Train Connection Protection

**Repository:** https://github.com/W-A-R-L-U/FrostGuard

**Built with:** AWS Strands Agents, Python, FastAPI, Next.js, Ollama, RailRadar, and NTES.

---

*FrostGuard aims to turn uncertain train connections into informed travel decisions.*
