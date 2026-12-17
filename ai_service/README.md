# AI Query Service

## Description

The AI Query Service answers visitor questions about HBntory products and
branch stock. The client web page sends a question to `POST /api/ask`, and
the service returns a short answer in natural language.

An AI agent (Google ADK) reads the question and calls the tools of the
Product MCP server (BE-06). The tools read the catalog from the Product API
and the stock from the Backoffice internal API. The agent never touches the
database, and it answers only from tool results.

```text
Visitor question
↓
app.py  ask()              → checks the question (1 to 500 characters)
↓
agent.py  ask_agent()      → new agent + new MCP connection for this question
↓
toolset.get_tools()        → stops with 503 if the MCP server is down
↓
Ollama (qwen2.5:7b)        → chooses a tool
↓
Product MCP server         → Product API (catalog) / Backoffice /internal (stock)
↓
Ollama                     → writes the answer from the tool result
↓
{"answer": "..."}
```

```text
Google ADK  →  LiteLLM  →  Ollama  →  qwen2.5:7b
Google ADK  →  McpToolset (Streamable HTTP)  →  Product MCP server
```

Each question is independent: the service keeps no conversation history.

## Requirements

| Item | Version / Value |
|---|---|
| OS | Ubuntu 24.04 (tested on WSL in Windows) |
| Python | 3.12 |
| Ollama | Installed locally |
| Model | qwen2.5:7b (7.6B parameters, Q4_K_M, about 4.7 GB) |
| RAM | 16 GB (the model needs about 5 to 6 GB free) |
| GPU | Not required. The model runs on the CPU |
| Python packages | Flask[async], google-adk, litellm, mcp, python-dotenv (see `requirements.txt`) |

The service needs these services running first:

| Service | Port | Why |
|---|---|---|
| Product API | 5001 | Catalog (names, prices, details) |
| Backoffice | 5000 | Stock through `/internal` |
| Product MCP server (BE-06) | 8000 | The tools the agent calls |
| Ollama | 11434 | The model |

## Setup

### 1. Create and activate the virtual environment

From the `ai_service/` folder:

```bash
cd ai_service
python3 -m venv venv
source venv/bin/activate
which python
# Expected: .../ai_service/venv/bin/python
```

Each service has its own virtual environment. Check `which python` in every
new terminal before you run anything.

### 2. Install Python dependencies

```bash
pip install -r requirements.txt
```

### 3. Pull the model and check it

```bash
curl -s http://localhost:11434
# Expected output: Ollama is running
ollama pull qwen2.5:7b
ollama show qwen2.5:7b
```

Make sure `tools` appears under **Capabilities** in `ollama show`.

## Configuration

Create your local `.env` file from the example:

```bash
cp .env.example .env
```

| Variable | Default | Description |
|---|---|---|
| `MODEL_NAME` | `ollama_chat/qwen2.5:7b` | Model in LiteLLM format. Use `ollama_chat/`, not `ollama/` (it can loop on tool calls) |
| `OLLAMA_API_BASE` | `http://localhost:11434` | Ollama server. Docker: `http://host.docker.internal:11434` |
| `MCP_SERVER_URL` | `http://127.0.0.1:8000/mcp` | Product MCP server. Docker: `http://mcp-server:8000/mcp` |
| `DEBUG_TOOLS` | `false` | `true` adds `tools_used` to the answer. For testing only |

Never commit `.env`. This service uses no API keys or tokens.

## How to Run

Start the services in this order, each in its own terminal:

| Terminal | Folder | Command |
|---|---|---|
| 1 | `hbntory-products-api/` | `HBN_PRODUCTS_PORT=5001 python3 app.py` |
| 2 | `backoffice/` (its `.venv`) | `flask --app app run --port 5000` |
| 3 | `product_mcp_server/` (its `.venv`) | `python3 server.py` |
| 4 | `ai_service/` (its `venv`) | `flask --app app run --port 5002` |

The service runs on `http://127.0.0.1:5002`.

To see which tools the agent called while testing:

```bash
DEBUG_TOOLS=true flask --app app run --port 5002
```

## API

### `POST /api/ask`

Request:

```json
{"question": "How many HB-LAP-1001 are in each branch?"}
```

Success (`200`):

```json
{"answer": "HB-LAP-1001 is available in Hasa with 10 units and in Damam with 4 units."}
```

With `DEBUG_TOOLS=true`, the answer also has
`"tools_used": ["get_product_availability"]`.

Errors:

| Status | Body | When |
|---|---|---|
| `400` | `{"error": "invalid_question", "message": "The question is required."}` | No question, empty, only spaces, not a string, or the body is not a JSON object |
| `400` | `{"error": "invalid_question", "message": "The question is too long (max 500)."}` | More than 500 characters |
| `503` | `{"error": "ai_unavailable", "message": "The assistant is not available now."}` | The MCP server or the model cannot be reached. The details go to the service log, not to the visitor |

If a tool reports that the Product API or the Backoffice is down, the
response is still `200`, and the answer says the information is not
available right now.

### Why REST

The service uses REST (`POST /api/ask`), not WebSockets (`DECISIONS.md`, D2).
Each question is independent and gets one full answer, so a simple request
and response is enough. The trade-off is no streaming: the visitor waits for
the full answer, so the client page shows a loading indicator.

### Debugging tool calls

Start the service with `DEBUG_TOOLS=true` to add `tools_used` to each answer
and see which MCP tools the agent called. Keep it `false` for visitors, so
internal tool names are not shown.

## Supported Questions

| Question type | Example | Tool |
|---|---|---|
| Product availability | How many HB-LAP-1001 are in each branch? | `get_product_availability` |
| Branch stock | What products does the Hasa branch have? | `get_branch_stock` |
| Product details | Tell me about HB-LAP-1001 | `get_product_details` |
| Shopping list | I want 2 HB-LAP-1001 and 5 HB-ACC-1212. Which branch should I visit? | `find_branches_for_order` |

Questions outside products, branches and stock get a short message that says
what the assistant can help with, and no tool is called.

## Example Output

```bash
curl -s -X POST http://127.0.0.1:5002/api/ask \
  -H "Content-Type: application/json" \
  -d '{"question": "I want 2 HB-LAP-1001 and 5 HB-ACC-1212. Which branch should I visit?"}'
```

```json
{"answer": "You can visit the Damam branch to get 2 HB-LAP-1001 and 5 HB-ACC-1212."}
```

## Troubleshooting

| Problem | Cause | Fix |
|---|---|---|
| `ModuleNotFoundError: No module named 'google'` (or `flask`) | Wrong or no virtual environment | `source venv/bin/activate`, then check `which python` |
| `503 ai_unavailable` | The MCP server is not running, or `MCP_SERVER_URL` is wrong | Start the MCP server (port 8000) and check `.env` |
| `Error: model 'qwen2.5:7b' not found` | Model not downloaded | `ollama pull qwen2.5:7b` |
| `curl` prints nothing | The service is not running (`curl -s` hides the error) | Start it with `flask --app app run --port 5002` |
| The answer says a product or branch was not found, but it exists | The model chose the wrong tool (seen with `qwen2.5:3b`) | Use `qwen2.5:7b`. Run with `DEBUG_TOOLS=true` to see the tool |
| A change in `agent.py` has no effect | The running server still has the old code | Stop the service (Ctrl+C) and start it again |

## Project Structure

```text
ai_service/
├── app.py            # Flask app: POST /api/ask, input checks, errors
├── agent.py          # ADK agent, MCP toolset, instruction, ask_agent()
├── .env.example
├── requirements.txt
└── README.md
```

## Known Limitations

- **English only:** the model answers English questions in English. An
  Arabic question may get an answer that switches to Chinese, because of how
  the model was trained.
- **Product type guessed from the SKU:** `get_branch_stock` returns only
  `sku` and `quantity`. The model may add a product type guessed from the SKU
  (for example "hard drives" for `HB-HDS-5301`). The SKUs and quantities are
  correct.
- **"Available" in product details:** the catalog only says whether a
  product is discontinued. The model may write "available" for a product
  that is not discontinued. This does not mean it is in stock in a branch.
  Stock answers come only from the stock tools.
- **Search and catalog list:** the agent also has `search_products` and
  `list_products`, but in tests the answers were not reliable: a search
  question got a question back instead of a tool call, and a catalog
  question got a very long answer. Ask with a SKU for the best results.
- **Model size:** `qwen2.5:3b` chose the wrong tool in tests. Use
  `qwen2.5:7b` or a larger model with the `tools` capability.
- **Speed:** each answer runs the model on the CPU. The first question after
  starting Ollama is slower because the model loads into memory.
- **No rate limit:** `POST /api/ask` is public and every request runs the
  model. Rate limiting is not part of this task.
- **No history:** every question is answered alone, without the previous
  questions.
