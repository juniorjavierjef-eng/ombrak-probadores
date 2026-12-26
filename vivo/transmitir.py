"""Corre en la Mac de prueba: sirve la pantalla del iPhone simulado en http://127.0.0.1:8717/<clave>/pantalla.jpg
Solo toma fotos mientras alguien mira. Uso: UDID=... VIVO_CLAVE=... python3 vivo/transmitir.py
VIVO_FOTO (para probar sin Mac): un archivo de imagen en vez del simulador."""
import hmac
import io
import os
import subprocess
import threading
import time
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path

from PIL import Image

CLAVE = os.environ["VIVO_CLAVE"]
PUERTO = int(os.environ.get("VIVO_PUERTO", "8717"))
TEMPORAL = Path(os.environ.get("RUNNER_TEMP", "/tmp")) / "vivo.png"
candado = threading.Lock()
ultima = {"hora": 0.0, "jpg": b""}


def foto():
    with candado:  # una sola captura a la vez, aunque pidan varias
        if time.time() - ultima["hora"] < 0.5 and ultima["jpg"]:
            return ultima["jpg"]
        origen = os.environ.get("VIVO_FOTO")
        if not origen:
            subprocess.run(["xcrun", "simctl", "io", os.environ["UDID"], "screenshot", "--type=png", str(TEMPORAL)],
                           capture_output=True, timeout=20, check=True)
            origen = TEMPORAL
        with Image.open(origen) as img:
            img = img.convert("RGB")
            img.thumbnail((480, 1100))
            salida = io.BytesIO()
            img.save(salida, "JPEG", quality=72)
        ultima.update(hora=time.time(), jpg=salida.getvalue())
        return ultima["jpg"]


class Pantalla(BaseHTTPRequestHandler):
    def do_GET(self):
        ruta = self.path.split("?")[0]
        if not hmac.compare_digest(ruta.encode(), f"/{CLAVE}/pantalla.jpg".encode()):
            return self.send_error(404)
        try:
            jpg = foto()
        except Exception:
            return self.send_error(503)
        self.send_response(200)
        self.send_header("Content-Type", "image/jpeg")
        self.send_header("Content-Length", str(len(jpg)))
        self.send_header("Cache-Control", "no-store")
        self.end_headers()
        self.wfile.write(jpg)

    def log_message(self, *a):  # la clave va en la ruta: nada al registro
        pass


if __name__ == "__main__":
    ThreadingHTTPServer(("127.0.0.1", PUERTO), Pantalla).serve_forever()
