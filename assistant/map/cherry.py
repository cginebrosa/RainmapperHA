"""Arranca la API local de Qwen para Cherry Studio. Cherry gestiona los MCP."""
import argparse
import shlex
import subprocess

from .llama_chat import check_port, exec_server, server_command


def command():
    return [*server_command(vision=True), "--no-webui", "--no-ui-mcp-proxy", "--cache-ram", "2048"]


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--open-app", action="store_true", help="Abrir también Cherry Studio")
    parser.add_argument("--check", action="store_true", help="Comprobar archivos y mostrar el comando sin arrancar")
    options = parser.parse_args()
    args = command()
    if options.check:
        print(shlex.join(args))
        return
    check_port()
    if options.open_app:
        subprocess.run(["/usr/bin/open", "-a", "Cherry Studio"], check=True)
    print("Cherry Studio · Qwen local · http://127.0.0.1:9931 · caché de conversaciones hasta 2 GiB\n"
          "Espera a que el servidor esté listo antes de preguntar. Pulsa Ctrl+C aquí para detener Qwen.",
          flush=True)
    exec_server(args)


if __name__ == "__main__":
    main()
