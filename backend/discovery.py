import hashlib
import os

import httpx

CATEGORIES = {
    "Restoran": ("amenity", "restaurant"),
    "Kafe": ("amenity", "cafe"),
    "Oto servisi": ("shop", "car_repair"),
    "Güzellik merkezi": ("shop", "beauty"),
    "Kuaför": ("shop", "hairdresser"),
    "Diş kliniği": ("amenity", "dentist"),
    "Otel": ("tourism", "hotel"),
    "Butik": ("shop", "clothes"),
    "Spor salonu": ("leisure", "fitness_centre"),
}


def identity(data):
    if data.get("osm_id"):
        return "osm:" + data["osm_id"]
    parts = [data["name"].strip().casefold(), (data.get("address") or "").strip().casefold(), (data.get("phone") or "").replace(" ", "")]
    return "manual:" + hashlib.sha256("|".join(parts).encode()).hexdigest()


def build_query(params):
    lat, lon = float(params["latitude"]), float(params["longitude"])
    radius = int(float(params["radius_km"]) * 1000)
    expressions = []
    for category in params["categories"]:
        key, value = CATEGORIES[category]
        expressions.append(f'nwr["{key}"="{value}"](around:{radius},{lat},{lon});')
    # Ask server for a bounded response; cannot claim complete coverage.
    return "[out:json][timeout:25];(" + "".join(expressions) + f");out center tags {min(params['limit'] * 3, 1500)};"


def discover(params):
    endpoint = os.getenv("OVERPASS_URL", "https://overpass-api.de/api/interpreter")
    if "overpass-api.de" in endpoint and not params.get("_public_opt_in") and os.getenv("ALLOW_PUBLIC_OVERPASS", "false").lower() != "true":
        raise ValueError(
            "Paylaşımlı Overpass sunucusu varsayılan olarak kapalı. Düşük hacimli yerel kullanım koşullarını okuyup Ayarlar üzerinden etkinleştirin veya kendi Overpass sunucunuzu yapılandırın."
        )
    with httpx.Client(timeout=35, trust_env=False) as client:
        response = client.post(endpoint, data={"data": build_query(params)}, headers={"User-Agent": "AILeadHunter/0.1 local-discovery"})
        if response.status_code in (429, 504):
            raise ValueError("Overpass yoğun veya kota dolu. Otomatik uç nokta değiştirilmedi; daha sonra yeniden deneyin.")
        response.raise_for_status()
        if len(response.content) > 8_000_000:
            raise ValueError("Yanıt boyutu sınırı aşıldı; yarıçapı küçültün.")
        body = response.json()
    results = []
    keyword = params.get("keyword", "").casefold()
    for element in body.get("elements", []):
        tags = element.get("tags", {})
        name = tags.get("name")
        if not name or (keyword and keyword not in name.casefold()):
            continue
        coords = element.get("center", element)
        website = tags.get("contact:website") or tags.get("website")
        if params.get("website_filter") == "present" and not website:
            continue
        if params.get("website_filter") == "unlisted" and website:
            continue
        category = next((label for label, (key, value) in CATEGORIES.items() if tags.get(key) == value), "İşletme")
        address = ", ".join(filter(None, [tags.get("addr:street"), tags.get("addr:housenumber"), tags.get("addr:suburb"), tags.get("addr:city")]))
        results.append(
            {
                "name": name,
                "category": category,
                "address": address,
                "website": website,
                "website_status": "present" if website else "unknown",
                "phone": tags.get("contact:phone") or tags.get("phone"),
                "email": tags.get("contact:email") or tags.get("email"),
                "instagram": tags.get("contact:instagram"),
                "latitude": coords.get("lat"),
                "longitude": coords.get("lon"),
                "osm_id": f"{element['type']}/{element['id']}",
                "source": f"https://www.openstreetmap.org/{element['type']}/{element['id']}",
                "verification": "Kamuya açık OSM kaydı; işletme tarafından doğrulanmadı.",
                "website_note": "OSM kaydında site bulunmaması, işletmenin web sitesi olmadığını kanıtlamaz.",
                "license": "OpenStreetMap contributors • ODbL 1.0",
            }
        )
        if len(results) >= params["limit"]:
            break
    return results, body.get("remark")
