"""Separate, disposable credentials for the private Mac preview only."""
from getpass import getpass
import json
import os
import sys
from tempfile import NamedTemporaryFile

from .map_read_local import ROOT

NAME = "carlostest"
STORE = ROOT / "local/runtime/map-assistant/preview/users.json"
FLAGS = ("can_use_map_assistant", "can_use_observations_map", "can_use_prediction_map", "can_use_historical_map")


def profile():
    users = json.loads((ROOT / "docker-data/users.json").read_bytes())["users"]
    user, = [u for u in users if u.get("username") == NAME]
    if user.get("role") != "basic" or user.get("enabled") is not True:
        raise ValueError("Cuenta local no disponible")
    return dict(username=NAME, role=user["role"], max_devices=user["max_devices"],
                enabled=True, must_change_password=False, **dict.fromkeys(FLAGS, True))


def main():
    if not sys.stdin.isatty():
        raise SystemExit("Abre el .command en Terminal.")
    sys.path.insert(0, str(ROOT / "rainmapper-app/app"))
    import web_server as web
    user = profile()
    print("Rainmapper · Solo visor de prueba del Mac · carlostest")
    print("Acceso al asistente, observaciones, Predictor e histórico de la copia local.")
    print("No se cambia ninguna cuenta de HA. Usa una contraseña nueva solo para esta prueba.")
    while True:
        password = getpass("Contraseña (mínimo 12 caracteres, no se verá al escribir): ")
        if len(password) >= 12 and password == getpass("Repítela: "):
            break
        print("Demasiado corta o no coincide. Vuelve a intentarlo.")
    user["password"] = web.hash_password(password)
    STORE.parent.mkdir(mode=0o700, parents=True, exist_ok=True)
    with NamedTemporaryFile(dir=STORE.parent, delete=False, mode="w") as tmp:
        json.dump({"users": [user]}, tmp)
    os.replace(tmp.name, STORE)
    print("Listo. Puedes cerrar Terminal y entrar como carlostest en el visor de prueba.")


if __name__ == "__main__":
    main()
