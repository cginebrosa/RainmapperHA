"""Interactive enrollment for this Mac. Not imported by the MCP server."""
import getpass
import http.client
import json
import os
import subprocess
import sys
import tempfile

from . import rainmapper_read as api


def login(ip, user, password, device):
    connection = http.client.HTTPConnection(ip, 8099, timeout=5)
    try:
        body = json.dumps({"username": user, "password": password, "device_id": device})
        connection.request("POST", "/auth/login", body=body, headers={
            "Content-Type": "application/json", "User-Agent": "Rainmapper-Mac-MCP",
        })
        response = connection.getresponse()
        if response.status == 401:
            raise api.Unavailable("Usuario o contraseña de Rainmapper incorrectos.")
        if response.status == 403:
            raise api.Unavailable("Acceso denegado. Revisa la cuenta y el límite de dispositivos de Rainmapper.")
        data = api.receive(response, 8192)
        if data.get("ok") is not True:
            raise ValueError
        return {"device_id": data["device_id"], "session_token": data["session_token"]}
    finally:
        connection.close()


def save(data):
    path = api.SESSION
    path.parent.mkdir(mode=0o700, parents=True, exist_ok=True)
    with tempfile.NamedTemporaryFile(dir=path.parent, mode="w", delete=False) as stream:
        try:
            json.dump(data, stream)
            stream.flush()
            os.replace(stream.name, path)
        finally:
            if os.path.exists(stream.name):
                os.unlink(stream.name)


def show_permissions(result):
    print("Permiso de observaciones:", "sí" if result["observaciones"] else "no")
    if not result["observaciones"]:
        print(api.OBSERVATION_HELP)


def connect():
    peer_id, ip = api.homeassistant()
    device = ""
    if api.SESSION.exists():
        with api.session() as existing:
            api.credentials(existing, peer_id)
            device = existing["device_id"]
        result = api.consult(api.STATUS)
        if result["ok"]:
            print("Ya estás conectado con Rainmapper.")
            show_permissions(result)
            return
        print(result["error"])
        if input("¿Renovar la sesión de este dispositivo? [s/N] ").strip().lower() != "s":
            return
    print(f"Rainmapper en homeassistant ({ip}, Tailscale). Sesión propia para el Mac.")
    user = input("Usuario de Rainmapper (vacío para cancelar): ").strip()
    if not user:
        return
    password = getpass.getpass("Contraseña de Rainmapper: ")
    if not password:
        return
    if api.homeassistant() != (peer_id, ip):
        raise api.Unavailable("Ha cambiado el destino. Conexión cancelada.")
    data = login(ip, user, password, device)
    data["peer_id"] = peer_id
    api.credentials(data, peer_id)
    save(data)
    print("Sesión guardada en el Mac. No se ha guardado la contraseña.")
    result = api.consult(api.STATUS)
    if result["ok"]:
        show_permissions(result)
    else:
        print(result["error"])


if __name__ == "__main__":
    if not sys.stdin.isatty() or not sys.stdout.isatty():
        sys.exit("Ejecuta esta orden en Terminal en tu Mac.")
    try:
        connect()
    except (KeyboardInterrupt, EOFError):
        sys.exit("Cancelado.")
    except api.Unavailable as exc:
        sys.exit(str(exc))
    except (OSError, ValueError, TypeError, KeyError, AttributeError,
            subprocess.SubprocessError, http.client.HTTPException):
        sys.exit("No se pudo completar la conexión. Comprueba Tailscale y Rainmapper.")
