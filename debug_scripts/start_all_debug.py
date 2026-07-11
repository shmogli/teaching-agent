#!/usr/bin/env python3
"""
Start all debug services in parallel: FastAPI backend + 5 MCP servers.

This allows you to debug the full system end-to-end with breakpoints across
all services. Each service runs in its own subprocess with inherited environment.

Usage:
  uv run python debug_scripts/start_all_debug.py

Services started:
  1. FastAPI backend (port 8000) — POST /chat entry point
  2. lecture_retriever MCP (port 8001) — Qdrant vector search
  3. concept_linker MCP (port 8002) — Concept linking
  4. paper_retriever MCP (port 8003) — Research paper search
  5. web_search MCP (port 8004) — Web search integration
  6. figure_generator MCP (port 8005) — AI diagram generation

To test end-to-end:
  curl -X POST http://localhost:8000/chat \\
    -H "Content-Type: application/json" \\
    -d '{"query": "What is RAG?", "session_id": "test-session"}'

Then watch variables in VS Code debugger to trace the request through all services.
"""
import asyncio
import subprocess
import sys
from pathlib import Path
import signal
import time

repo_root = Path(__file__).parent.parent
sys.path.insert(0, str(repo_root))

# Import to validate config
from src.agent.config import settings

# Services to start: (service_name, module_path, port_env_var, port_number)
SERVICES = [
    ("FastAPI Backend", "uvicorn", ["src.agent.main:app", "--host", "0.0.0.0", "--port", "8000", "--reload"], "AGENT_PORT", 8000),
    ("lecture_retriever", "src.agent.tools.lecture_retriever.server", [], "MCP_LECTURE_RETRIEVER_PORT", 8001),
    ("concept_linker", "src.agent.tools.concept_linker.server", [], "MCP_CONCEPT_LINKER_PORT", 8002),
    ("paper_retriever", "src.agent.tools.paper_retriever.server", [], "MCP_PAPER_RETRIEVER_PORT", 8003),
    ("web_search", "src.agent.tools.web_search.server", [], "MCP_WEB_SEARCH_PORT", 8004),
    ("figure_generator", "src.agent.tools.figure_generator.server", [], "MCP_FIGURE_GENERATOR_PORT", 8005),
]

processes = []


def cleanup_handler(signum, frame):
    """Handle Ctrl+C gracefully by terminating all child processes."""
    print("\n\n🛑 Shutting down all services...")
    for name, proc in processes:
        if proc.poll() is None:  # Process is still running
            print(f"  Terminating {name}...")
            proc.terminate()
            try:
                proc.wait(timeout=3)
            except subprocess.TimeoutExpired:
                print(f"    Force killing {name}...")
                proc.kill()
    print("✅ All services stopped.")
    sys.exit(0)


async def main():
    """Start all services and wait for them."""
    signal.signal(signal.SIGINT, cleanup_handler)

    print("=" * 80)
    print("🚀 Teaching Agent — Full Stack Debug Mode")
    print("=" * 80)
    print("\nStarting all services in parallel...\n")

    for service_name, module, extra_args, port_env_var, port_num in SERVICES:
        print(f"  Starting {service_name} on port {port_num}...")

        if module == "uvicorn":
            # Special case for uvicorn (external command)
            cmd = ["uv", "run", "uvicorn"] + extra_args
        else:
            # MCP servers: run as Python module
            cmd = ["uv", "run", "python", "-m", module] + extra_args

        try:
            proc = subprocess.Popen(
                cmd,
                cwd=repo_root,
                stdout=subprocess.PIPE,
                stderr=subprocess.STDOUT,
                text=True,
                bufsize=1,
            )
            processes.append((service_name, proc))
        except Exception as e:
            print(f"    ❌ Failed to start {service_name}: {e}")
            cleanup_handler(None, None)
            sys.exit(1)

    print("\n" + "=" * 80)
    print("✅ All services started. Waiting for logs...\n")
    print("Endpoints:")
    print("  FastAPI:             http://localhost:8000")
    print("  OpenAPI Docs:        http://localhost:8000/docs")
    print("  lecture_retriever:   http://localhost:8001")
    print("  concept_linker:      http://localhost:8002")
    print("  paper_retriever:     http://localhost:8003")
    print("  web_search:          http://localhost:8004")
    print("  figure_generator:    http://localhost:8005")
    print("\nPress Ctrl+C to stop all services.")
    print("=" * 80 + "\n")

    # Monitor all processes
    while True:
        for name, proc in processes:
            if proc.poll() is not None:
                print(f"\n⚠️  {name} exited with code {proc.returncode}")

        time.sleep(1)


if __name__ == "__main__":
    asyncio.run(main())
