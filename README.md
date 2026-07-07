# 🤖 Agent S3 — Standalone Setup

> **Agent S3** is the latest generation of [Agent-S](https://github.com/simular-ai/Agent-S) by Simular AI — the first autonomous GUI agent to surpass human-level performance on OSWorld (72.60%).  
> This folder contains everything you need to get it running from scratch.

---

## 📋 Table of Contents

1. [Prerequisites](#prerequisites)
2. [Installation](#installation)
3. [API Key Configuration](#api-key-configuration)
4. [Grounding Model Setup](#grounding-model-setup)
5. [Running the Agent](#running-the-agent)
6. [Configuration Reference](#configuration-reference)
7. [Folder Structure](#folder-structure)
8. [Troubleshooting](#troubleshooting)

---

## Prerequisites

| Requirement | Version | Notes |
|---|---|---|
| **Python** | 3.9 – 3.12 | 3.13+ not supported |
| **Tesseract OCR** | Any | Required by `pytesseract` |
| **OS** | macOS / Linux / Windows | Single-monitor recommended |

### Install Tesseract

```bash
# macOS
brew install tesseract

# Ubuntu / Debian
sudo apt-get install tesseract-ocr

# Windows — download installer from:
# https://github.com/UB-Mannheim/tesseract/wiki
```

---

## Installation

### 1. Create a Virtual Environment (Recommended)

```bash
python -m venv .venv
source .venv/bin/activate        # macOS / Linux
.\.venv\Scripts\activate         # Windows
```

### 2. Install Dependencies

**Option A — Editable install (recommended for development)**
```bash
pip install -e .
```

**Option B — Requirements file only**
```bash
pip install -r requirements.txt
```

---

## API Key Configuration

Copy the template and fill in your keys:

```bash
cp .env.example .env
```

Then open `.env` and add the keys for the provider(s) you want to use:

| Provider | Required Variables |
|---|---|
| **OpenAI** (recommended) | `OPENAI_API_KEY` |
| **Anthropic** | `ANTHROPIC_API_KEY` |
| **Gemini** | `GEMINI_API_KEY`, `GEMINI_ENDPOINT_URL` |
| **Azure OpenAI** | `AZURE_OPENAI_API_KEY`, `AZURE_OPENAI_ENDPOINT`, `OPENAI_API_VERSION` |
| **Open Router** | `OPENROUTER_API_KEY`, `OPEN_ROUTER_ENDPOINT_URL` |
| **vLLM** (local) | `vLLM_API_KEY`, `vLLM_ENDPOINT_URL` |
| **Parasail** | `PARASAIL_API_KEY` |
| **HuggingFace** (grounding) | `HF_TOKEN`, `HF_ENDPOINT_URL` |

> You only need to fill in the provider(s) you actually use.

---

## Grounding Model Setup

Agent S3 requires a **separate grounding model** that maps action descriptions to screen coordinates (e.g., "click the OK button" → pixel `(452, 312)`).

### Recommended: UI-TARS-1.5-7B on HuggingFace Inference Endpoints

1. Go to [HuggingFace Inference Endpoints](https://ui.endpoints.huggingface.co/)
2. Create a new endpoint for [`ByteDance-Seed/UI-TARS-1.5-7B`](https://huggingface.co/ByteDance-Seed/UI-TARS-1.5-7B)
3. Copy the endpoint URL into your `.env`:

```bash
HF_TOKEN=hf_your_token_here
HF_ENDPOINT_URL=https://your-endpoint.endpoints.huggingface.cloud/v1
```

### Grounding Dimensions

Set these to match your grounding model's output resolution:

| Model | Width | Height |
|---|---|---|
| UI-TARS-1.5-7B | `1920` | `1080` |
| UI-TARS-72B | `1000` | `1000` |

---

## Running the Agent

### Option 1 — Python Script (SDK)

```bash
# Interactive mode (prompts you for tasks)
python run_agent.py

# Single task mode
python run_agent.py --task "Open Safari and search for the weather in New York"
```

Pass provider settings as environment variables (or set them in `.env`):

```bash
AGENT_S3_PROVIDER=openai \
AGENT_S3_GROUND_URL=https://your-endpoint.hf.space/v1 \
python run_agent.py --task "Close VS Code"
```

### Option 2 — CLI (after `pip install -e .`)

```bash
agent_s3 \
    --provider openai \
    --model gpt-5-2025-08-07 \
    --ground_provider huggingface \
    --ground_url https://your-endpoint.hf.space/v1 \
    --ground_model ui-tars-1.5-7b \
    --grounding_width 1920 \
    --grounding_height 1080
```

#### With Local Code Execution (Optional)

> ⚠️ **Warning**: This executes arbitrary Python/Bash code on your machine. Only use in trusted environments.

```bash
agent_s3 \
    --provider openai \
    --model gpt-5-2025-08-07 \
    --ground_provider huggingface \
    --ground_url https://your-endpoint.hf.space/v1 \
    --ground_model ui-tars-1.5-7b \
    --grounding_width 1920 \
    --grounding_height 1080 \
    --enable_local_env
```

### Option 3 — Pure Python SDK

```python
import io
import pyautogui
from dotenv import load_dotenv
from gui_agents.s3.agents.agent_s import AgentS3
from gui_agents.s3.agents.grounding import OSWorldACI

load_dotenv()

engine_params = {
    "engine_type": "openai",
    "model": "gpt-5-2025-08-07",
}

engine_params_for_grounding = {
    "engine_type": "huggingface",
    "model": "ui-tars-1.5-7b",
    "base_url": "https://your-endpoint.hf.space/v1",
    "grounding_width": 1920,
    "grounding_height": 1080,
}

grounding_agent = OSWorldACI(
    platform="darwin",  # "darwin" | "linux" | "windows"
    engine_params_for_generation=engine_params,
    engine_params_for_grounding=engine_params_for_grounding,
    width=1920,
    height=1080,
)

agent = AgentS3(
    engine_params,
    grounding_agent,
    platform="darwin",
    max_trajectory_length=8,
    enable_reflection=True,
)

# Take a screenshot and run one step
screenshot = pyautogui.screenshot()
buf = io.BytesIO()
screenshot.save(buf, format="PNG")

info, actions = agent.predict(
    instruction="Open the calculator app",
    observation={"screenshot": buf.getvalue()},
)

exec(actions[0])
```

---

## Configuration Reference

### `run_agent.py` Environment Variables

| Variable | Default | Description |
|---|---|---|
| `AGENT_S3_PROVIDER` | `openai` | Main LLM provider |
| `AGENT_S3_MODEL` | `gpt-5-2025-08-07` | Main LLM model name |
| `AGENT_S3_MODEL_URL` | _(empty)_ | Custom base URL for main LLM |
| `AGENT_S3_MODEL_API_KEY` | _(empty)_ | API key override for main LLM |
| `AGENT_S3_GROUND_PROVIDER` | `huggingface` | Grounding model provider |
| `AGENT_S3_GROUND_URL` | _(required)_ | Grounding model endpoint URL |
| `AGENT_S3_GROUND_MODEL` | `ui-tars-1.5-7b` | Grounding model name |
| `AGENT_S3_GROUND_API_KEY` | _(empty)_ | API key for grounding endpoint |
| `AGENT_S3_GROUNDING_WIDTH` | `1920` | Grounding output resolution width |
| `AGENT_S3_GROUNDING_HEIGHT` | `1080` | Grounding output resolution height |
| `AGENT_S3_MAX_TRAJECTORY` | `8` | Max image turns in memory |
| `AGENT_S3_REFLECTION` | `true` | Enable reflection sub-agent |
| `AGENT_S3_LOCAL_ENV` | `false` | Enable local code execution |

### Supported `--provider` / `engine_type` Values

| Value | Provider |
|---|---|
| `openai` | OpenAI |
| `anthropic` | Anthropic |
| `gemini` | Google Gemini |
| `azure` | Azure OpenAI |
| `huggingface` | HuggingFace TGI |
| `vllm` | vLLM (local) |
| `open_router` | Open Router |
| `parasail` | Parasail |
| `ollama` | Ollama (local) |

---

## Folder Structure

```
agent_s3_setup/
├── .env.example          ← API key template — copy to .env
├── requirements.txt      ← All Python dependencies
├── setup.py              ← Installable package (pip install -e .)
├── run_agent.py          ← Ready-to-run Python script
├── README.md             ← This file
└── gui_agents/
    ├── __init__.py
    ├── utils.py
    └── s3/               ← Agent S3 source code
        ├── __init__.py
        ├── cli_app.py    ← CLI entry point (agent_s3 command)
        ├── agents/
        │   ├── agent_s.py     ← AgentS3 class
        │   ├── grounding.py   ← OSWorldACI grounding agent
        │   ├── worker.py      ← Worker agent (action generation)
        │   └── code_agent.py  ← Code execution sub-agent
        ├── core/
        │   ├── engine.py      ← LLM provider engines
        │   ├── mllm.py        ← LMMAgent wrapper
        │   └── module.py      ← BaseModule
        ├── memory/
        │   └── procedural_memory.py  ← System prompts & memory
        ├── utils/
        │   ├── common_utils.py
        │   ├── formatters.py
        │   └── local_env.py   ← Local code execution environment
        └── bbon/
            ├── behavior_narrator.py  ← Behavior Best-of-N
            └── comparative_judge.py
```

---

## Troubleshooting

### `tesseract is not installed or not in PATH`
Install Tesseract: `brew install tesseract` (macOS) or `sudo apt install tesseract-ocr` (Linux).

### `OPENAI_API_KEY not set`
Make sure you've copied `.env.example` to `.env` and filled in your key, and that `load_dotenv()` is called before importing the agent.

### `HF_ENDPOINT_URL must be provided`
Your grounding model endpoint URL is missing. Set `HF_ENDPOINT_URL` in your `.env` file.

### Import errors after `pip install -r requirements.txt`
Try the editable install instead: `pip install -e .` — this ensures the `gui_agents` package is on the Python path.

### `paddleocr` install fails
Try: `pip install paddlepaddle paddleocr --index-url https://pypi.tuna.tsinghua.edu.cn/simple` or install CPU-only: `pip install paddlepaddle-cpu`.

---

## Credits

Built on [Agent-S](https://github.com/simular-ai/Agent-S) by [Simular AI](https://simular.ai).  
Paper: [The Unreasonable Effectiveness of Scaling Agents for Computer Use](https://arxiv.org/abs/2510.02250)
