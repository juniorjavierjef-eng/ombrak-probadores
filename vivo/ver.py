"""En tu computadora: junta en una página las pantallas de los iPhone de prueba, en vivo.
Uso: python vivo/ver.py   ->  http://127.0.0.1:8720
La dirección de cada celular llega cifrada y solo se abre con tu llave privada (~/.mobile-agent-testers)."""
import json
import os
import re
import shutil
import subprocess
import threading
import time
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path

RAIZ = Path(__file__).resolve().parent.parent
PUERTO = int(os.environ.get("PORT") or os.environ.get("VER_PUERTO", "8720"))
estado = {"aviso": "Buscando celulares…", "celulares": []}
conocidos = {}


def openssl():
    lugar = shutil.which("openssl")
    if lugar:
        return lugar
    for base in (os.environ.get("ProgramFiles", r"C:\Program Files"),):
        p = Path(base) / "Git/usr/bin/openssl.exe"
        if p.exists():
            return str(p)
    raise RuntimeError("Falta openssl (viene con Git para Windows)")


def git(*a, **k):
    return subprocess.run(["git", *a], cwd=RAIZ, capture_output=True, timeout=60, check=True, **k).stdout


def llave():
    if os.environ.get("VIVO_LLAVE"):
        return os.environ["VIVO_LLAVE"]
    origen = git("remote", "get-url", "origin").decode().strip()
    dueno, repo = re.search(r"[/:]([^/:]+)/([^/]+?)(?:\.git)?$", origen).groups()
    return str(Path.home() / ".mobile-agent-testers" / f"{dueno}_{repo}.pem")


def abrir(ref):
    git("fetch", "-q", "origin", ref)
    cifrado = git("show", "FETCH_HEAD:vivo.enc")
    claro = subprocess.run([openssl(), "pkeyutl", "-decrypt", "-inkey", llave(), "-pkeyopt", "rsa_padding_mode:oaep"],
                           input=cifrado, capture_output=True, timeout=20, check=True).stdout
    dato = json.loads(claro)
    if not re.fullmatch(r"https://[a-z0-9-]+\.trycloudflare\.com/[0-9a-f]{48}/pantalla\.jpg", dato["url"]) \
            and not (os.environ.get("VIVO_PRUEBA") and dato["url"].startswith("http://127.0.0.1:")):
        raise ValueError("dirección no esperada")
    return dato


def nombres():
    try:
        return {p["id"]: p.get("nombre", p["id"]) for p in json.loads((RAIZ / "personas.json").read_text(encoding="utf-8"))}
    except (OSError, ValueError):
        return {}


def vigilar():
    while True:
        try:
            refs = {}
            for linea in git("ls-remote", "origin", "refs/vivo/*").decode().splitlines():
                sha, ref = linea.split("\t")
                m = re.fullmatch(r"refs/vivo/(\d+)-([A-Za-z0-9_-]+)", ref)
                if m:
                    refs[ref] = (int(m[1]), m[2], sha)
            ultimo = max([v[0] for v in refs.values()] + [v["numero"] for v in conocidos.values()], default=0)
            for ref, (numero, persona, sha) in refs.items():
                if numero == ultimo and conocidos.get(ref, {}).get("sha") != sha:
                    d = abrir(ref)
                    conocidos[ref] = {"numero": numero, "sha": sha, "url": d["url"], "equipo": d["equipo"],
                                      "nombre": nombres().get(persona, persona)}
            for ref in list(conocidos):
                if conocidos[ref]["numero"] != ultimo:
                    del conocidos[ref]
            estado["celulares"] = [{"id": r, "url": c["url"], "nombre": c["nombre"], "equipo": c["equipo"], "vivo": r in refs}
                                   for r, c in sorted(conocidos.items())]
            estado["aviso"] = "" if conocidos else "Aún no hay celulares encendidos. Aparecen solos aquí."
        except subprocess.CalledProcessError as e:
            estado["aviso"] = "No pude leer el repositorio o la llave: " + e.stderr.decode(errors="replace").strip()[-160:]
        except Exception as e:
            estado["aviso"] = f"Reintentando… ({e})"
        time.sleep(6)


PAGINA = """<!doctype html><html lang="es"><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<title>OMBRAK en vivo</title><style>
body{margin:0;background:#000;color:#fff;font:15px -apple-system,"Segoe UI",sans-serif}
h1{font-size:28px;margin:28px 28px 4px}#aviso{margin:0 28px;color:#98989f}
#lista{display:flex;flex-wrap:wrap;gap:32px;padding:28px}
.cel{width:270px}.marco{border:8px solid #2c2c2e;border-radius:40px;overflow:hidden;background:#1c1c1e;min-height:480px}
.marco img{display:block;width:100%}.n{font-weight:600;margin:14px 0 2px}.e{color:#98989f;font-size:13px}
.p{display:inline-block;width:8px;height:8px;border-radius:50%;background:#30d158;margin-right:6px}.fin .p{background:#636366}
</style><h1>Celulares en vivo</h1><p id="aviso"></p><div id="lista"></div><script>
const cels=new Map(),lista=document.getElementById('lista');
function pedir(c){if(!c.vivo)return;const i=new Image();
 i.onload=()=>{c.img.src=i.src;c.img.hidden=false;c.e.textContent=c.equipo+' · en vivo';setTimeout(()=>pedir(c),700)};
 i.onerror=()=>{if(c.vivo)c.e.textContent=c.equipo+' · conectando…';setTimeout(()=>pedir(c),3000)};
 i.src=c.url+'?t='+Date.now()}
async function mirar(){try{const s=await(await fetch('/estado')).json();
 document.getElementById('aviso').textContent=s.aviso;
 const ids=new Set(s.celulares.map(c=>c.id));
 for(const [id,c] of cels)if(!ids.has(id)){c.vivo=false;c.caja.remove();cels.delete(id)}
 for(const d of s.celulares){let c=cels.get(d.id);
  if(!c){const caja=document.createElement('div');caja.className='cel';
   caja.innerHTML='<div class="marco"><img hidden alt=""></div><div class="n"><span class="p"></span><span class="t"></span></div><div class="e"></div>';
   c={caja,img:caja.querySelector('img'),e:caja.querySelector('.e'),equipo:d.equipo,url:d.url,vivo:d.vivo};
   caja.querySelector('.t').textContent=d.nombre;c.e.textContent=d.equipo+' · conectando…';lista.append(caja);cels.set(d.id,c);pedir(c)}
  c.url=d.url;if(c.vivo&&!d.vivo){c.vivo=false;c.e.textContent=c.equipo+' · terminó'}
  caja_fin(c)}}catch(e){}setTimeout(mirar,3000)}
function caja_fin(c){c.caja.classList.toggle('fin',!c.vivo)}
mirar()</script></html>"""


class Pagina(BaseHTTPRequestHandler):
    def do_GET(self):
        if self.headers.get("Host", "").split(":")[0] not in ("127.0.0.1", "localhost"):
            return self.send_error(403)
        cuerpo, tipo = (json.dumps(estado).encode(), "application/json") if self.path == "/estado" else (PAGINA.encode(), "text/html; charset=utf-8")
        self.send_response(200)
        self.send_header("Content-Type", tipo)
        self.send_header("Content-Length", str(len(cuerpo)))
        self.send_header("Cache-Control", "no-store")
        self.end_headers()
        self.wfile.write(cuerpo)

    def log_message(self, *a):
        pass


if __name__ == "__main__":
    threading.Thread(target=vigilar, daemon=True).start()
    print(f"Abre http://127.0.0.1:{PUERTO}", flush=True)
    ThreadingHTTPServer(("127.0.0.1", PUERTO), Pagina).serve_forever()
