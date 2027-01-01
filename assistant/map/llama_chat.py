"""Start the Mac's Qwen model with Llama Chat and the Rainmapper stdio tools."""
import argparse
import errno
import json
import os
from pathlib import Path
import shutil
import signal
import socket
import subprocess
import sys

from assistant.rag.llama_cpp import MODEL

ROOT = Path(__file__).resolve().parents[2]
PYTHON = ROOT / "mcp/.venv/bin/python"
GGUF = Path.home() / ".lmstudio/models/ISTA-DASLab/Qwen4-35B-A3B-GSQ-RCO-GGUF" / MODEL
PROJECTOR = GGUF.with_name("mmproj-Qwen4-35B-A3B-BF16.gguf")


def server_command(*, vision):
    """Local inference settings shared by Llama Chat and Cherry Studio."""
    server = shutil.which("llama-server")
    if not server or not GGUF.is_file() or not GGUF.with_name(MODEL.replace("00001-", "00002-")).is_file():
        sys.exit("Falta llama-server o alguno de los dos archivos GGUF de Qwen4.")
    if vision and not PROJECTOR.is_file():
        sys.exit("Falta el proyector de visión de Qwen4.")
    projector = ["--mmproj", str(PROJECTOR)] if vision else []
    # Either slot can use the full context when the other is idle.
    context = "65536"
    return [server, "-m", str(GGUF), *projector, "-c", context, "-ngl", "24", "-np", "2",
            "--kv-unified", "--kv-unified-per-slot", context,
            "--load-mode", "mmap", "--lazy-mode", "on", "--no-warmup", "--reasoning", "off",
            "--offline", "--host", "127.0.0.1", "--cors-origins", "http://127.0.0.1:9931",
            "--port", "9931"]


def command(*, vision=False, ui_mcp_proxy=False, local=False):
    args = server_command(vision=vision)
    if not PYTHON.is_file():
        sys.exit("Falta el entorno Python para MCP. Revisa docs/map-assistant/mcp.md.")
    if local:
        # Fail before loading the model if the local copy cannot serve the catalog.
        module = ["assistant.evaluation.map_read_local", "--stdio"]
        check = "from assistant.evaluation.map_read_local import check_chat; check_chat()"
    else:
        module = ["assistant.map.mcp_server"]
        check = "import assistant.map.mcp_server"
    subprocess.run([str(PYTHON), "-B", "-c", check], cwd=ROOT, check=True)
    config = {"mcpServers": {"rainmapper": {
        "command": str(PYTHON), "args": ["-B", "-m", *module],
        "cwd": str(ROOT), "timeout_ms": 12000,
    }}}
    if ui_mcp_proxy:
        args.append("--ui-mcp-proxy")
    return [*args, "--mcp-servers-json", json.dumps(config)]


def check_port():
    """Avoid trying to start a second copy or interrupting an active chat."""
    with socket.socket() as probe:
        result = probe.connect_ex(("127.0.0.1", 9931))
        if result == 0:
            sys.exit("El puerto 9931 ya está en uso. Comprueba con lsof -nP -iTCP:9931 -sTCP:LISTEN. "
                     "Para cambiar entre Llama Chat y Cherry, espera a que termine el turno "
                     "y pulsa Ctrl+C en la terminal del servidor anterior.")
        if result != errno.ECONNREFUSED:
            sys.exit(f"No se pudo comprobar el puerto 9931. {os.strerror(result)}")


def exec_server(args):
    # Ignore any inherited settings enabling custom tools, proxies or remote access.
    env = {k: v for k, v in os.environ.items() if not k.startswith("LLAMA_ARG_")}
    if not (ROOT / "local/runtime/map-assistant/ha-bridge.json").is_file():
        return os.execve(args[0], args, env)

    # Forward Terminal signals once. Keep the bridge only for this server's lifetime.
    server = subprocess.Popen(args, env=env, start_new_session=True)
    bridge = None

    def stop(signum, frame):
        if server.poll() is None:
            server.send_signal(signum)

    for sig in (signal.SIGINT, signal.SIGTERM, signal.SIGHUP):
        signal.signal(sig, stop)
    try:
        try:
            bridge = subprocess.Popen([str(ROOT / "asistente_ha.command"), "--auto"],
                                      cwd=ROOT, stdin=subprocess.DEVNULL, env=env)
        except OSError as exc:
            print(f"No se pudo iniciar el enlace del mapa. {exc}", file=sys.stderr)
        sys.exit(server.wait())
    finally:
        if bridge is not None and bridge.poll() is None:
            bridge.terminate()
            try:
                bridge.wait(timeout=3)
            except subprocess.TimeoutExpired:
                bridge.kill()
                bridge.wait()


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--local", action="store_true", help="Usar la copia local de Rainmapper con sesión temporal")
    parser.add_argument("--vision", action="store_true", help="Cargar también el proyector visual de Qwen4")
    parser.add_argument("--ui-mcp-proxy", action="store_true",
                        help="Permitir a Llama Chat usar el proxy MCP para destinos públicos sin CORS")
    options = parser.parse_args()
    check_port()
    args = command(vision=options.vision, ui_mcp_proxy=options.ui_mcp_proxy, local=options.local)
    print("Rainmapper ·", "copia local con sesión temporal" if options.local else "Home Assistant por Tailscale",
          "· http://127.0.0.1:9931/", flush=True)
    exec_server(args)
