#!/usr/bin/env python3
"""Actualiza reviews.json con las reseñas de Google (Places API New).
Variables de entorno (secretos del repositorio):
  GOOGLE_PLACES_API_KEY  (obligatorio)  y  GOOGLE_PLACE_ID (opcional: si falta se usa el de reviews.json)
Si faltan o la consulta falla, NO modifica nada (el sitio conserva las reseñas actuales)."""
import json, os, sys, urllib.request, urllib.error, datetime

KEY = os.environ.get("GOOGLE_PLACES_API_KEY", "").strip()
PID = os.environ.get("GOOGLE_PLACE_ID", "").strip()
if not PID:
    try:
        with open("reviews.json", encoding="utf-8") as _f:
            PID = (json.load(_f).get("_google_place_id") or "").strip()
    except Exception:
        PID = ""
if not KEY or not PID:
    print("Faltan GOOGLE_PLACES_API_KEY o el Place ID: no se cambia nada.")
    sys.exit(0)

url = f"https://places.googleapis.com/v1/places/{PID}?languageCode=es"
req = urllib.request.Request(url, headers={
    "X-Goog-Api-Key": KEY,
    "X-Goog-FieldMask": "rating,userRatingCount,googleMapsUri,reviews",
})
try:
    with urllib.request.urlopen(req, timeout=30) as r:
        data = json.load(r)
except (urllib.error.URLError, urllib.error.HTTPError, ValueError) as e:
    print("Error consultando Google, no se cambia nada:", e)
    sys.exit(0)

reviews = []
for i, rv in enumerate(data.get("reviews", []), 1):
    texto = ((rv.get("text") or rv.get("originalText") or {}).get("text") or "").strip()
    if not texto:
        continue
    atrib = rv.get("authorAttribution") or {}
    autor = atrib.get("displayName") or "Cliente de Google"
    foto = atrib.get("photoUri") or ""
    if foto.startswith("//"):
        foto = "https:" + foto
    iniciales = "".join(p[0] for p in autor.split()[:2]).upper() or "G"
    reviews.append({
        "id": i, "author": autor, "initials": iniciales,
        "rating": int(rv.get("rating", 5)),
        "date": rv.get("relativePublishTimeDescription", ""),
        "date_iso": (rv.get("publishTime") or "")[:7],
        "photo": foto, "author_url": atrib.get("uri") or "",
        "service": "", "text": texto, "verified": True, "source": "Google Reviews",
    })

if not reviews or not data.get("rating"):
    print("Google no devolvió reseñas: no se cambia nada.")
    sys.exit(0)

with open("reviews.json", encoding="utf-8") as f:
    actual = json.load(f)
previas = actual.get("reviews", [])
vistos = {(r["author"].strip().lower(), r["text"].strip()[:60].lower()) for r in reviews}
conservadas = [r for r in previas if (r.get("author","").strip().lower(), r.get("text","").strip()[:60].lower()) not in vistos]
reviews = (reviews + conservadas)[:12]   # nuevas primero; se acumulan hasta 12
for i, r in enumerate(reviews, 1):
    r["id"] = i
actual.update({
    "_last_updated": datetime.date.today().isoformat(),
    "_google_place_id": PID,
    "_google_maps_url": data.get("googleMapsUri", actual.get("_google_maps_url", "")),
    "aggregate": {"rating": data["rating"], "total_reviews": data.get("userRatingCount", len(reviews)), "platform": "Google Reviews"},
    "reviews": reviews,
})
with open("reviews.json", "w", encoding="utf-8") as f:
    json.dump(actual, f, ensure_ascii=False, indent=2)
print(f"reviews.json actualizado con {len(reviews)} reseñas.")
