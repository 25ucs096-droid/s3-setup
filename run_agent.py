"""
run_agent.py — Agent S3 Python SDK example
===========================================
A clean, ready-to-run example of using Agent S3 via the Python SDK.

Usage:
    python run_agent.py
    python run_agent.py --task "Open Safari and search for the weather"

Prerequisites:
    1. Copy .env.example to .env and fill in your API keys.
    2. Install dependencies: pip install -r requirements.txt  (or: pip install -e .)
    3. Have a grounding model endpoint running (e.g. UI-TARS on HuggingFace Endpoints).
    4. macOS only: brew install tesseract
"""

import argparse
import io
import os
import platform
import time
from PIL import Image
import pyautogui
from dotenv import load_dotenv

# Load environment variables from .env file
load_dotenv()

from gui_agents.s3.agents.agent_s import AgentS3
from gui_agents.s3.agents.grounding import OSWorldACI
from gui_agents.s3.utils.local_env import LocalEnv

# ---------------------------------------------------------------------------
# Configuration — Edit these or pass via CLI args / environment variables
# ---------------------------------------------------------------------------

# Main generation model (the "brain")
PROVIDER = os.getenv("AGENT_S3_PROVIDER", "openai")
MODEL = os.getenv("AGENT_S3_MODEL", "gpt-5-2025-08-07")
MODEL_URL = os.getenv("AGENT_S3_MODEL_URL", "")          # Leave empty for default provider endpoint
MODEL_API_KEY = os.getenv("AGENT_S3_MODEL_API_KEY", "")  # Leave empty to use provider env var

# Grounding model (translates actions → screen coordinates)
# Recommended: UI-TARS-1.5-7B on HuggingFace Inference Endpoints
GROUND_PROVIDER = os.getenv("AGENT_S3_GROUND_PROVIDER", "huggingface")
GROUND_URL = os.getenv("AGENT_S3_GROUND_URL", "")        # e.g. https://your-endpoint.hf.space/v1
GROUND_MODEL = os.getenv("AGENT_S3_GROUND_MODEL", "ui-tars-1.5-7b")
GROUND_API_KEY = os.getenv("AGENT_S3_GROUND_API_KEY", "")

# Grounding resolution — must match your grounding model's output coordinate space
# UI-TARS-1.5-7B → 1920x1080  |  UI-TARS-72B → 1000x1000
GROUNDING_WIDTH = int(os.getenv("AGENT_S3_GROUNDING_WIDTH", "1920"))
GROUNDING_HEIGHT = int(os.getenv("AGENT_S3_GROUNDING_HEIGHT", "1080"))

# Agent settings
MAX_TRAJECTORY_LENGTH = int(os.getenv("AGENT_S3_MAX_TRAJECTORY", "8"))
ENABLE_REFLECTION = os.getenv("AGENT_S3_REFLECTION", "true").lower() == "true"
ENABLE_LOCAL_ENV = os.getenv("AGENT_S3_LOCAL_ENV", "false").lower() == "true"

# Max steps per task
MAX_STEPS = 15

# ---------------------------------------------------------------------------
# Helpers
# ---------------------------------------------------------------------------

def scale_screen_dimensions(width: int, height: int, max_dim: int = 2400):
    """Scale screen dimensions to fit within the grounding model's context limit."""
    scale = min(max_dim / width, max_dim / height, 1.0)
    return int(width * scale), int(height * scale)


def capture_screenshot(scaled_width: int, scaled_height: int) -> bytes:
    """Capture a screenshot and return it as PNG bytes."""
    screenshot = pyautogui.screenshot()
    screenshot = screenshot.resize((scaled_width, scaled_height), Image.LANCZOS)
    buf = io.BytesIO()
    screenshot.save(buf, format="PNG")
    return buf.getvalue()


def run_task(agent: AgentS3, instruction: str, scaled_width: int, scaled_height: int):
    """Run a single task through the agent loop."""
    print(f"\n{'='*60}")
    print(f"🤖 Task: {instruction}")
    print(f"{'='*60}\n")

    agent.reset()
    obs = {}

    for step in range(MAX_STEPS):
        print(f"\n🔄 Step {step + 1}/{MAX_STEPS}: Capturing screen and predicting action...")

        # Capture current screen
        obs["screenshot"] = capture_screenshot(scaled_width, scaled_height)

        # Get next action from the agent
        info, actions = agent.predict(instruction=instruction, observation=obs)
        action = actions[0]

        print(f"📋 Action: {action[:200]}{'...' if len(action) > 200 else ''}")

        # Check for terminal states
        action_lower = action.lower()
        if "done" in action_lower or "fail" in action_lower:
            status = "✅ Task completed!" if "done" in action_lower else "❌ Task failed."
            print(f"\n{status}")
            break

        if "next" in action_lower:
            print("⏭️  Skipping to next step...")
            continue

        if "wait" in action_lower:
            print("⏳ Agent requested wait — sleeping 5s...")
            time.sleep(5)
            continue

        # Execute the action
        try:
            time.sleep(1.0)
            exec(action)
            time.sleep(1.0)
        except Exception as e:
            print(f"⚠️  Action execution error: {e}")

    else:
        print(f"\n⚠️  Reached max steps ({MAX_STEPS}) without completing the task.")


# ---------------------------------------------------------------------------
# Main
# ---------------------------------------------------------------------------

def build_agent() -> tuple[AgentS3, int, int]:
    """Instantiate and return the Agent S3 and screen dimensions."""

    # Engine params for the main reasoning model
    engine_params = {
        "engine_type": PROVIDER,
        "model": MODEL,
        "base_url": MODEL_URL or None,
        "api_key": MODEL_API_KEY or None,
    }

    # Engine params for the grounding model
    engine_params_for_grounding = {
        "engine_type": GROUND_PROVIDER,
        "model": GROUND_MODEL,
        "base_url": GROUND_URL,
        "api_key": GROUND_API_KEY or None,
        "grounding_width": GROUNDING_WIDTH,
        "grounding_height": GROUNDING_HEIGHT,
    }

    # Detect current platform
    current_platform = platform.system().lower()  # darwin | linux | windows

    # Optional: local code execution environment
    local_env = None
    if ENABLE_LOCAL_ENV:
        print("⚠️  WARNING: Local coding environment enabled — arbitrary code will run locally!")
        local_env = LocalEnv()

    # Get screen resolution and scale it
    screen_width, screen_height = pyautogui.size()
    scaled_width, scaled_height = scale_screen_dimensions(screen_width, screen_height)

    # Build the grounding agent (translates actions → coordinates/pyautogui calls)
    grounding_agent = OSWorldACI(
        env=local_env,
        platform=current_platform,
        engine_params_for_generation=engine_params,
        engine_params_for_grounding=engine_params_for_grounding,
        width=screen_width,
        height=screen_height,
    )

    # Build the main Agent S3
    agent = AgentS3(
        engine_params,
        grounding_agent,
        platform=current_platform,
        max_trajectory_length=MAX_TRAJECTORY_LENGTH,
        enable_reflection=ENABLE_REFLECTION,
    )

    return agent, scaled_width, scaled_height


def main():
    parser = argparse.ArgumentParser(
        description="Run Agent S3 — autonomous GUI agent by Simular AI.",
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog="""
Examples:
  python run_agent.py
  python run_agent.py --task "Open Safari and go to github.com"
  python run_agent.py --task "Create a new file called notes.txt on the Desktop"

Environment variables (can also be set in .env):
  AGENT_S3_PROVIDER         Main model provider  (default: openai)
  AGENT_S3_MODEL            Main model name      (default: gpt-5-2025-08-07)
  AGENT_S3_GROUND_PROVIDER  Grounding provider   (default: huggingface)
  AGENT_S3_GROUND_URL       Grounding endpoint   (required)
  AGENT_S3_GROUND_MODEL     Grounding model name (default: ui-tars-1.5-7b)
  AGENT_S3_GROUNDING_WIDTH  Grounding width      (default: 1920)
  AGENT_S3_GROUNDING_HEIGHT Grounding height     (default: 1080)
        """
    )
    parser.add_argument(
        "--task",
        type=str,
        default=None,
        help="Task instruction for Agent S3 to perform. If omitted, enters interactive mode.",
    )
    args = parser.parse_args()

    print("🚀 Initializing Agent S3...")
    agent, scaled_width, scaled_height = build_agent()
    print("✅ Agent S3 ready!\n")

    if args.task:
        # Single task mode
        run_task(agent, args.task, scaled_width, scaled_height)
    else:
        # Interactive loop
        print("💬 Interactive mode — type your task and press Enter.")
        print("   Type 'quit' or 'exit' to stop.\n")
        while True:
            try:
                task = input("Task › ").strip()
                if task.lower() in ("quit", "exit", "q"):
                    print("👋 Goodbye!")
                    break
                if not task:
                    continue
                run_task(agent, task, scaled_width, scaled_height)
            except KeyboardInterrupt:
                print("\n\n👋 Goodbye!")
                break


if __name__ == "__main__":
    main()
