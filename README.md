
# ResolveAI

### Agentic Customer Support and Business Process Automation

ResolveAI is an agentic AI application designed to
demonstrate autonomous customer-support investigation,
dynamic tool selection, persistent conversation memory,
business process automation and human-supervised execution.

The application integrates large language models with
deterministic business logic, structured tools, persistent
databases and an interactive web interface.

## Key Features

- Autonomous multi-step customer-support investigations
- Dynamic tool selection and structured tool calling
- Order tracking and inventory verification
- Refund and replacement eligibility evaluation
- Dynamic prompt and context engineering
- Persistent conversation memory
- Human-in-the-loop approval and rejection
- Controlled database-modifying operations
- Execution budgets and input validation
- Customer-specific business workspaces
- Observable agent execution activity
- Structured audit logging
- Automated testing and agent evaluation

## Technology Stack

| Component | Technology |
|---|---|
| Language | Python 3.12 |
| Language model | OpenAI GPT-OSS 20B |
| Inference provider | Groq |
| Agent framework | LangChain |
| Orchestration | LangGraph |
| Validation | Pydantic |
| Database | SQLite |
| Checkpointing | LangGraph SQLite Saver |
| Frontend | Streamlit |
| Testing | Pytest |
| Dependency management | uv |

## System Architecture

```mermaid
flowchart TD
    A[Streamlit Web Application]
    B[Application Service Layer]
    C[LangChain Agent]
    D[Dynamic Prompt Middleware]
    E[Execution Guardrails]
    F[Human Approval Middleware]
    G[Structured Business Tools]
    H[Deterministic Business Logic]
    I[(Business Database)]
    J[(Agent Checkpoints)]
    K[Groq GPT-OSS 20B]
    L[Audit Logs]

    A --> B
    B --> C
    B --> L
    C --> D
    C --> E
    C --> F
    C --> K
    C --> J
    C --> G
    G --> H
    H --> I
```

## Agent Capabilities

### Read Operations

- Retrieve order details
- Track shipments
- Check inventory
- Evaluate return eligibility
- Calculate estimated refunds
- Retrieve support-ticket status

### Supervised Write Operations

- Create support tickets
- Register pending refund requests
- Register pending replacement requests

Write operations require explicit human approval
before execution.

Registering a request does not perform an actual
financial transaction or replacement shipment.

## Local Installation

### Prerequisites

- Python 3.12
- Git
- uv
- A Groq API key

### Clone the repository

```bash
git clone https://github.com/Ahmad022/ResolveAI.git
cd ResolveAI
```

### Install dependencies

```bash
uv sync --locked
```

### Configure environment variables

```bash
cp .env.example .env
```

Open `.env` and configure:

```ini
GROQ_API_KEY=YOUR_GROQ_API_KEY
GROQ_MODEL=openai/gpt-oss-20b
LANGGRAPH_STRICT_MSGPACK=true
```

Never commit the actual `.env` file.

### Initialise the database

```bash
uv run python database.py
```

### Launch the application

```bash
uv run streamlit run app.py --server.address 127.0.0.1
```

Open http://localhost:8501 in your browser.

## Demonstration Customers

| Customer ID | Customer |
|---|---|
| C-001 | Ali Demo |
| C-002 | Sara Demo |
| C-003 | Ahmed Demo |

The application automatically initialises fictional
customer, product, order and business policy records.

## Example Agent Request

My headphones from order ORD-1004 arrived damaged.
Check whether I am eligible for a replacement.
If replacement stock is unavailable, investigate
a refund and register a refund request if eligible.

The agent investigates the order, evaluates the
business policy, checks replacement inventory,
considers alternative resolutions and requests
human approval before registering a write operation.

## Automated Testing

```bash
uv run python -m pytest tests/ -v
```

The test suite covers:

- Business logic
- Structured tool interfaces
- Prompt construction
- Persistent memory
- Human approval and rejection
- Reliability guardrails
- Application service integration
- Streamlit interface interactions

## Agent Evaluation

Execute one benchmark scenario:

```bash
uv run python evaluate_agent.py --case E01
```

Execute the complete evaluation:

```bash
uv run python evaluate_agent.py --repeats 1
```

Repeated evaluation:

```bash
uv run python evaluate_agent.py --repeats 3 --delay 5
```

Evaluation reports include tool observations,
approval checks, reported token usage, execution
latency and fields for human behavioural assessment.

## Security and Limitations

ResolveAI is an educational prototype.

- Customer identities and reviewer roles are simulated.
- The application does not implement production authentication.
- Only fictional business data should be used.
- API credentials must be stored outside source control.
- Human approval does not override deterministic business rules.
- SQLite files may not survive cloud infrastructure replacement.
- Execution controls do not guarantee complete resistance
  to prompt injection or exactly-once execution.

Do not use this application for real financial
transactions or sensitive customer information.

## Educational Purpose

ResolveAI demonstrates the progressive development
of agentic AI applications, beginning with language
model integration and advancing to autonomous
orchestration, persistent memory, human supervision,
reliability engineering and application deployment.

It is designed to support hands-on Agentic AI
education and practical software engineering.
