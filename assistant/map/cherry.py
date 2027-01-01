"""Arranca la API local de Qwen para Cherry Studio. Cherry gestiona los MCP."""
import argparse
import shlex
import subprocess

from .llama_chat import check_port, command as chat_command, exec_server, server_command


def command(*, llama_chat=False):
    if llama_chat:
        # Match llama_chat_start.sh, including the proxy for browser MCP connections.
        args = chat_command(vision=True, local=True, ui_mcp_proxy=True)
    else:
        args = [*server_command(vision=True), "--no-webui", "--no-ui-mcp-proxy"]
    return [*args, "--cache-ram", "2048"]


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--open-app", action="store_true", help="Abrir también Cherry Studio")
    parser.add_argument("--llama-chat", action="store_true", help="Activar Llama Chat con el MCP de la copia local")
    parser.add_argument("--check", action="store_true", help="Comprobar archivos y mostrar el comando sin arrancar")
    options = parser.parse_args()
    args = command(llama_chat=options.llama_chat)
    if options.check:
        print(shlex.join(args))
        return
    check_port()
    if options.llama_chat:
        print("Llama Chat · Rainmapper (copia del Mac) · http://127.0.0.1:9931/", flush=True)
    if options.open_app:
        subprocess.run(["/usr/bin/open", "-a", "Cherry Studio"], check=True)
    print("Cherry Studio · Qwen local · http://127.0.0.1:9931 · caché de conversaciones hasta 2 GiB\n"
          "Espera a que el servidor esté listo antes de preguntar. Pulsa Ctrl+C aquí para detener Qwen.",
          flush=True)
    exec_server(args)


if __name__ == "__main__":
    main()
