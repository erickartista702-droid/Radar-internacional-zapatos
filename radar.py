import os
import urllib.request
import urllib.parse
import json
import xml.etree.ElementTree as ET
from datetime import datetime, timezone

# Credenciales cargadas desde GitHub Secrets
PHONE_ID = (os.environ.get("WHATSAPP_PHONE_ID") or "").strip()
TOKEN = (os.environ.get("WHATSAPP_TOKEN") or "").strip()
RECIPIENT = (os.environ.get("WHATSAPP_PHONE") or "").strip()

# Modelos y marcas clave a vigilar (bota baja / baloncesto / running)
KEYWORDS = [
    "sabrina 2", "sabrina 3", "curry 11", "curry 12",
    "way of wade", "all city", "kobe", "on cloud", "book 1"
]

# Fuentes RSS de novedades globales y ofertas con envío a Madrid / España
FEEDS = [
    ("Novedad Global (SneakerNews)", "https://sneakernews.com/feed/"),
    ("Novedad Global (KicksOnFire)", "https://www.kicksonfire.com/feed/"),
    ("Ofertas Espana / Madrid (Google News ES)", "https://news.google.com/rss/search?q=zapatillas+baloncesto+ofertas+espana+madrid&hl=es&gl=ES&ceid=ES:es"),
    ("Tiendas Europa EU43 (Nike / Basket4Ballers / 24Segons)", "https://news.google.com/rss/search?q=%22Nike%22+OR+%22Basket4Ballers%22+OR+%2224Segons%22+baloncesto+envio+espana&hl=es&gl=ES&ceid=ES:es")
]


def buscar_novedades():
    hallazgos = []
    headers = {
        "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/124.0.0.0 Safari/537.36",
        "Accept": "application/rss+xml, application/xml, text/xml, */*"
    }

    for fuente, url in FEEDS:
        try:
            req = urllib.request.Request(url, headers=headers)
            with urllib.request.urlopen(req, timeout=15) as resp:
                xml_data = resp.read()
            root = ET.fromstring(xml_data)
            items = root.findall(".//item")[:12]

            for item in items:
                titulo = (item.findtext("title", "") or "").strip()
                enlace = (item.findtext("link", "") or "").strip()
                titulo_lower = titulo.lower()

                if any(k in titulo_lower for k in KEYWORDS):
                    hallazgos.append(f"[{fuente}] {titulo}\n{enlace}")
        except Exception as e:
            print(f"Aviso en {fuente}: {e}")

    return hallazgos[:8]


def enviar_whatsapp(mensaje):
    if not all([PHONE_ID, TOKEN, RECIPIENT]):
        print("Faltan variables de entorno de WhatsApp o estan vacias.")
        return

    url = f"https://graph.facebook.com/v21.0/{PHONE_ID}/messages"
    payload = {
        "messaging_product": "whatsapp",
        "to": RECIPIENT,
        "type": "text",
        "text": {"preview_url": False, "body": mensaje}
    }

    data = json.dumps(payload).encode("utf-8")
    req = urllib.request.Request(
        url,
        data=data,
        headers={
            "Authorization": f"Bearer {TOKEN}",
            "Content-Type": "application/json"
        },
        method="POST"
    )

    try:
        with urllib.request.urlopen(req, timeout=15) as resp:
            print("Respuesta WhatsApp:", resp.status, resp.read().decode("utf-8"))
    except Exception as e:
        print("Error enviando WhatsApp:", e)


if __name__ == "__main__":
    fecha = datetime.now(timezone.utc).strftime("%d/%m/%Y %H:%M UTC")
    resultados = buscar_novedades()

    if resultados:
        cuerpo = (
            f"*RADAR ZAPATOS (Europa / Madrid · Novedades)*\n"
            f"{fecha} | Talla ref: EU 43 / US 9.5\n\n"
            + "\n\n".join(resultados)
        )
    else:
        cuerpo = (
            f"*RADAR ZAPATOS activo ({fecha})*\n"
            f"Sin novedades nuevas en este corte para tus modelos vigilados con envio a Madrid/Europa."
        )

    enviar_whatsapp(cuerpo)
