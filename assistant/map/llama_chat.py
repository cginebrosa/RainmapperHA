"""Start the Mac's existing llama.cpp setup with only the Rainmapper stdio tools."""
import argparse
import json
import os
from pathlib import Path
import shutil
import socket
import subprocess
import sys

from assistant.rag.llama_cpp import MODEL

ROOT = Path(__file__).resolve().parents[2]
PYTHON = ROOT / "mcp/.venv/bin/python"
GGUF = Path.home() / ".lmstudio/models/ISTA-DASLab/Qwen4-35B-A3B-GSQ-RCO-GGUF" / MODEL
PROJECTOR = GGUF.with_name("mmproj-Qwen4-35B-A3B-BF16.gguf")


def command(*, vision=False, ui_mcp_proxy=False):
    server = shutil.which("llama-server")
    if not server or not GGUF.is_file() or not GGUF.with_name(MODEL.replace("00001-", "00002-")).is_file():
        sys.exit("Falta llama-server o alguno de los dos archivos GGUF de Qwen4.")
    if not PYTHON.is_file():
        sys.exit("Falta el entorno Python para MCP. Revisa docs/map-assistant/mcp.md.")
    if vision and not PROJECTOR.is_file():
        sys.exit("Falta el proyector de visión de Qwen4.")
    subprocess.run([str(PYTHON), "-B", "-c", "import assistant.map.mcp_server"], cwd=ROOT, check=True)
    config = {"mcpServers": {"rainmapper": {
        "command": str(PYTHON), "args": ["-B", "-m", "assistant.map.mcp_server"],
        "cwd": str(ROOT), "timeout_ms": 12000,
    }}}
    projector = ["--mmproj", str(PROJECTOR)] if vision else []
    return [server, "-m", str(GGUF), *projector, "-c", "65536", "-ngl", "24", "-np", "1",
            "--load-mode", "mmap", "--lazy-mode", "on", "--no-warmup", "--reasoning", "off",
            "--offline", "--host", "127.0.0.1", "--cors-origins", "http://127.0.0.1:9931",
            "--port", "9931", *(["--ui-mcp-proxy"] if ui_mcp_proxy else []),
            "--mcp-servers-json", json.dumps(config)]


def check_port():
    """Avoid trying to start a second copy or interrupting an active chat."""
    with socket.socket() as probe:
        if probe.connect_ex(("127.0.0.1", 9931)) == 0:
            sys.exit("El puerto 9931 ya está en uso. Comprueba con lsof -nP -iTCP:9931 -sTCP:LISTEN. "
                     "Si ya es tu Llama Chat, abre http://127.0.0.1:9931/. Para cambiar de modalidad, "
                     "espera a que termine el turno y detén el servidor anterior en su terminal.")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--vision", action="store_true", help="Cargar también el proyector visual de Qwen4")
    parser.add_argument("--ui-mcp-proxy", action="store_true",
                        help="Permitir a Llama Chat usar el proxy MCP para destinos públicos sin CORS")
    options = parser.parse_args()
    check_port()
    args = command(vision=options.vision, ui_mcp_proxy=options.ui_mcp_proxy)
    # Ignore any inherited settings enabling custom tools, proxies or remote access.
    env = {k: v for k, v in os.environ.items() if not k.startswith("LLAMA_ARG_")}
    os.execve(args[0], args, env)
