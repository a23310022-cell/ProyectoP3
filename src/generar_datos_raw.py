"""
generar_datos_raw.py
--------------------
Pobla la zona RAW (bronce) del Data Lake del proyecto
"Detección de QR dinámicos (modo offline/online) con Python + React
 y encriptación dinámica Fernet + Ed25519".

Genera / copia:
  raw/audio/     -> 120 clips .wav (Free Spoken Digit Dataset) usados como comandos de voz
  raw/imagenes/  -> 200 capturas .png de QR (4 clases) simulando la cámara del escáner
  raw/texto/     -> 300 logs/tickets .txt de validación en español (5 tipos)
  raw/series/    -> escaneos_diarios.csv (214 días) con validaciones por día

Uso:  python src/generar_datos_raw.py [ruta_fsdd_recordings]
Todo es reproducible (semilla fija).
"""
import os, sys, json, shutil, base64, random, datetime as dt
import numpy as np
import pandas as pd
import qrcode
import cv2
from cryptography.fernet import Fernet
from cryptography.hazmat.primitives.asymmetric.ed25519 import Ed25519PrivateKey

SEED = 7
random.seed(SEED); np.random.seed(SEED)
BASE = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "datalake")
RAW = os.path.join(BASE, "raw")
for z in ["raw/audio", "raw/imagenes", "raw/texto", "raw/series",
          "processed", "curated"]:
    os.makedirs(os.path.join(BASE, z), exist_ok=True)

# ------------------------------------------------------------------ AUDIO
def copiar_audio(fsdd_dir):
    """Comandos de voz: dígitos 0-3 = acciones de la app
    0 -> 'cancelar', 1 -> 'escanear', 2 -> 'sincronizar', 3 -> 'generar QR'."""
    destino = os.path.join(RAW, "audio")
    if len(os.listdir(destino)) >= 120:
        return
    hablantes = ["george", "jackson", "lucas", "nicolas", "theo", "yweweler"]
    n = 0
    for d in range(4):
        for h in hablantes:
            for i in range(5):
                f = f"{d}_{h}_{i}.wav"
                src = os.path.join(fsdd_dir, f)
                if os.path.exists(src):
                    shutil.copy(src, os.path.join(destino, f)); n += 1
    print("audio copiado:", n)

# ------------------------------------------------------------------ IMAGENES
FERNET = Fernet(Fernet.generate_key())
SK = Ed25519PrivateKey.generate()

def payload(clase, i):
    ts = 1767225600 + i * 37
    if clase == "fernet_dinamico":
        return FERNET.encrypt(json.dumps({"uid": i, "ts": ts, "ttl": 30}).encode()).decode()
    if clase == "ed25519_firmado":
        msg = f"{i}|{ts}".encode()
        return base64.urlsafe_b64encode(msg + SK.sign(msg)).decode()
    if clase == "estatico_url":
        return f"https://qr.app/e/{i}"
    return None

def capturar(img, rng):
    """Simula la captura de la cámara: perspectiva, brillo, desenfoque, ruido."""
    h, w = img.shape
    pad = 40
    img = cv2.copyMakeBorder(img, pad, pad, pad, pad, cv2.BORDER_CONSTANT, value=235)
    h, w = img.shape
    j = rng.integers(-18, 18, size=(4, 2)).astype(np.float32)
    src = np.float32([[0, 0], [w, 0], [w, h], [0, h]])
    img = cv2.warpPerspective(img, cv2.getPerspectiveTransform(src, src + j), (w, h),
                              borderValue=235)
    img = img.astype(np.float32) * rng.uniform(0.6, 1.1) + rng.uniform(-25, 25)
    k = int(rng.choice([1, 3, 5]))
    img = cv2.GaussianBlur(img, (k, k), 0)
    img = img + rng.normal(0, 8, img.shape)
    return np.clip(img, 0, 255).astype(np.uint8)

def generar_imagenes(n_por_clase=50):
    destino = os.path.join(RAW, "imagenes")
    if len(os.listdir(destino)) >= 4 * n_por_clase:
        return
    rng = np.random.default_rng(SEED)
    clases = ["fernet_dinamico", "ed25519_firmado", "estatico_url", "sin_qr"]
    for c in clases:
        for i in range(n_por_clase):
            p = payload(c, i)
            if p is None:  # fondo/textura sin QR (falsos positivos del escáner)
                base = rng.integers(120, 240, (40, 40)).astype(np.uint8)
                img = cv2.resize(base, (300, 300), interpolation=cv2.INTER_CUBIC)
                for _ in range(rng.integers(3, 8)):
                    x, y = rng.integers(0, 260, 2)
                    cv2.rectangle(img, (int(x), int(y)), (int(x + rng.integers(10, 60)),
                                  int(y + rng.integers(10, 60))), int(rng.integers(0, 120)), -1)
            else:
                qr = qrcode.QRCode(error_correction=qrcode.constants.ERROR_CORRECT_M,
                                   box_size=4, border=2)
                qr.add_data(p); qr.make(fit=True)
                img = np.array(qr.make_image(fill_color="black",
                                             back_color="white").convert("L"))
                img = cv2.resize(img, (300, 300), interpolation=cv2.INTER_NEAREST)
            img = capturar(img, rng)
            cv2.imwrite(os.path.join(destino, f"{c}__{i:03d}.png"), img)
    print("imágenes generadas:", 4 * n_por_clase)

# ------------------------------------------------------------------ TEXTO
PLANTILLAS = {
 "token_expirado": [
  "el codigo qr expiro antes de que el guardia lo escaneara, marca token caducado",
  "me sale que el qr ya vencio, la ventana de {t} segundos es muy corta",
  "token fernet rechazado por ttl excedido, el reloj del celular estaba atrasado",
  "el qr dinamico se regenera muy rapido y la camara no alcanza a leerlo",
  "error de expiracion: el timestamp del token es anterior al permitido",
  "los usuarios reclaman que el codigo caduca mientras hacen fila en la entrada",
 ],
 "firma_invalida": [
  "la verificacion ed25519 fallo, la firma no coincide con la clave publica",
  "qr alterado detectado: firma invalida en el payload recibido",
  "despues de rotar las llaves los codigos viejos marcan firma incorrecta",
  "alguien intento usar una captura modificada del qr y el sistema la rechazo",
  "la clave publica cacheada en el dispositivo no corresponde a la del servidor",
  "error de integridad al verificar la firma digital del codigo",
 ],
 "modo_offline": [
  "sin conexion a internet el escaner valido en modo offline con la cache local",
  "la sincronizacion pendiente tardo {t} minutos al recuperar la red",
  "en el estacionamiento no hay señal y la app entra a modo sin conexion",
  "registros guardados en local no se subieron al servidor despues de reconectar",
  "la cola de validaciones offline crecio y se duplicaron algunos registros",
  "el modo offline funciona pero no puede revisar revocaciones recientes",
 ],
 "lectura_camara": [
  "la camara no enfoca el qr con poca luz en la entrada",
  "el escaner no detecta el codigo cuando la pantalla tiene mucho brillo",
  "lectura lenta en celulares de gama baja, tarda {t} segundos en reconocer",
  "el qr impreso esta arrugado y la deteccion falla varias veces",
  "reflejo en la pantalla del usuario impide leer el codigo",
  "la camara trasera no abre en el navegador y no se puede escanear",
 ],
 "rendimiento_servidor": [
  "el endpoint de validacion respondio en {t} ms en hora pico",
  "tiempo de respuesta alto del servidor python durante el evento",
  "muchas peticiones simultaneas saturaron la api de verificacion",
  "timeout al consultar la base de datos de tokens revocados",
  "el uso de cpu del servidor llego al limite durante el acceso masivo",
  "la latencia de la validacion online subio y la fila se hizo larga",
 ],
}
PREFIJOS = ["", "ticket: ", "reporte de usuario: ", "log app react: ", "soporte: ",
            "guardia de acceso: ", "incidencia: "]
SUFIJOS = ["", " por favor revisar", " paso varias veces hoy", " en el evento del sabado",
           " desde android", " desde iphone", " urgente", " en la sucursal centro",
           " con la version 2.1 de la app", " no es la primera vez"]

def generar_textos(n_por_tipo=60):
    destino = os.path.join(RAW, "texto")
    if len(os.listdir(destino)) >= 5 * n_por_tipo:
        return
    k = 0
    for tipo, pls in PLANTILLAS.items():
        for i in range(n_por_tipo):
            frase = random.choice(pls).format(t=random.choice([5, 10, 15, 30, 45, 120, 800]))
            if random.random() < 0.35:  # a veces el usuario mezcla dos frases del mismo tema
                frase += ". " + random.choice(pls).format(t=random.choice([5, 30, 900]))
            doc = (random.choice(PREFIJOS) + frase + random.choice(SUFIJOS)).strip()
            doc = doc[0].upper() + doc[1:] + random.choice([".", "!!", ".", "..."])
            fecha = dt.date(2026, 5, 1) + dt.timedelta(days=random.randint(0, 213))
            with open(os.path.join(destino, f"{tipo}__{i:03d}.txt"), "w", encoding="utf-8") as f:
                f.write(f"fecha: {fecha}\ntipo: {tipo}\n\n{doc}\n")
            k += 1
    print("textos generados:", k)

# ------------------------------------------------------------------ SERIE
def generar_serie():
    """Validaciones de QR por día (online + offline) del 1-may-2026 al 30-nov-2026."""
    f = os.path.join(RAW, "series", "escaneos_diarios.csv")
    if os.path.exists(f):
        return
    rng = np.random.default_rng(SEED)
    fechas = pd.date_range("2026-05-01", "2026-11-30", freq="D")
    n = len(fechas)
    t = np.arange(n)
    tendencia = 1800 + 6.5 * t                       # adopción creciente del sistema
    semanal = np.array([1.10, 1.12, 1.08, 1.15, 1.25, 0.70, 0.60])  # lun..dom
    estac = semanal[fechas.dayofweek]
    e = np.zeros(n)
    for i in range(1, n):                              # ruido AR(1)
        e[i] = 0.55 * e[i - 1] + rng.normal(0, 90)
    total = tendencia * estac + e
    offline_pct = np.clip(0.18 + rng.normal(0, 0.03, n), 0.05, 0.4)
    df = pd.DataFrame({
        "fecha": fechas.date,
        "validaciones_totales": total.round().astype(int),
        "validaciones_offline": (total * offline_pct).round().astype(int),
        "rechazos_firma": rng.poisson(4 + 0.01 * t),
        "rechazos_expirado": rng.poisson(25 + 0.04 * t),
        "latencia_p95_ms": (180 + 0.045 * total + rng.normal(0, 25, n)).round(1),
    })
    df.to_csv(f, index=False)
    print("serie generada:", n, "días")

if __name__ == "__main__":
    fsdd = sys.argv[1] if len(sys.argv) > 1 else "free-spoken-digit-dataset-master/recordings"
    if os.path.isdir(fsdd):
        copiar_audio(fsdd)
    generar_imagenes(); generar_textos(); generar_serie()
