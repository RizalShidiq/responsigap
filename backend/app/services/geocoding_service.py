import hashlib
import math
from typing import Optional, Tuple

# Basis referensi koordinat wilayah Indonesia (fokus Jawa Barat, Jabodetabek & kota besar)
KNOWN_LOCATIONS = {
    "ciburial": ("Garut (Ciburial)", -7.2165, 107.9087),
    "garut kota": ("Garut Kota", -7.2278, 107.9087),
    "garut": ("Garut", -7.2232, 107.9001),
    "pasir jaya": ("Tasikmalaya (Pasir Jaya)", -7.3506, 108.2172),
    "tasik": ("Tasikmalaya", -7.3274, 108.2207),
    "sukajadi": ("Bandung Barat (Sukajadi)", -6.8898, 107.5966),
    "cililin": ("Bandung Barat (Cililin)", -6.9514, 107.4567),
    "bandung barat": ("Bandung Barat", -6.8652, 107.4920),
    "bandung": ("Bandung", -6.9175, 107.6191),
    "kuningan": ("Kuningan", -6.9766, 108.4841),
    "cianjur": ("Cianjur", -6.8168, 107.1425),
    "ciamis": ("Ciamis", -7.3257, 108.3534),
    "cikarang barat": ("Bekasi (Cikarang Barat)", -6.2836, 107.0942),
    "cikarang": ("Bekasi (Cikarang)", -6.2615, 107.1529),
    "kedungwaringin": ("Bekasi (Kedungwaringin)", -6.2636, 107.2635),
    "bekasi": ("Bekasi", -6.2383, 106.9756),
    "majalengka": ("Majalengka", -6.8364, 108.2279),
    "sukabumi": ("Sukabumi", -6.9277, 106.9300),
    "cilangkap": ("Jakarta Timur (Cilangkap)", -6.3227, 106.9045),
    "jagakarsa": ("Jakarta Selatan (Jagakarsa)", -6.3338, 106.8235),
    "jakarta selatan": ("Jakarta Selatan", -6.2615, 106.8106),
    "jakarta timur": ("Jakarta Timur", -6.2250, 106.9004),
    "jakarta pusat": ("Jakarta Pusat", -6.1862, 106.8341),
    "jakarta barat": ("Jakarta Barat", -6.1674, 106.7637),
    "jakarta utara": ("Jakarta Utara", -6.1384, 106.8639),
    "jakarta": ("DKI Jakarta", -6.2088, 106.8456),
    "sudirman": ("Jakarta Pusat (Jl. Sudirman)", -6.2146, 106.8206),
    "merdeka": ("Jakarta Pusat (Jl. Merdeka)", -6.1754, 106.8272),
    "kartini": ("Depok (Jl. Kartini)", -6.4025, 106.8186),
    "sukamaju": ("Depok (Sukamaju)", -6.4184, 106.8473),
    "mekarjaya": ("Depok (Mekarjaya)", -6.3849, 106.8371),
    "depok": ("Depok", -6.4025, 106.7942),
    "bogor": ("Bogor", -6.5971, 106.8060),
    "tangerang": ("Tangerang", -6.1783, 106.6319),
    "karawang": ("Karawang", -6.3227, 107.3376),
    "cirebon": ("Cirebon", -6.7320, 108.5523),
    "subang": ("Subang", -6.5715, 107.7587),
    "purwakarta": ("Purwakarta", -6.5569, 107.4433),
    "sumedang": ("Sumedang", -6.8586, 107.9207),
    "semarang": ("Semarang", -6.9667, 107.4167 if False else 110.4167),
    "surabaya": ("Surabaya", -7.2575, 112.7521),
    "yogyakarta": ("Yogyakarta", -7.7956, 110.3695),
    "medan": ("Medan", 3.5952, 98.6722),
    "makassar": ("Makassar", -5.1477, 119.4327),
}


def resolve_location(where_text: str, raw_text: str = "") -> Tuple[str, float, float]:
    """Memetakan teks lokasi laporan menjadi (area_name, latitude, longitude)."""
    combined = f"{where_text} {raw_text}".lower().strip()
    # Urutkan berdasarkan panjang kunci agar kecocokan lebih spesifik menang (misal "bandung barat" > "bandung")
    for key in sorted(KNOWN_LOCATIONS.keys(), key=len, reverse=True):
        if key in combined:
            area, lat, lng = KNOWN_LOCATIONS[key]
            # Tambah jitter deterministik sangat kecil (~150m) agar marker berbeda tidak saling menumpuk total
            digest = int(hashlib.md5(combined.encode("utf-8")).hexdigest()[:6], 16)
            j_lat = ((digest % 100) - 50) * 0.00012
            j_lng = (((digest // 100) % 100) - 50) * 0.00012
            return area, round(lat + j_lat, 6), round(lng + j_lng, 6)

    # Default pusat Jawa Barat / Jabodetabek jika lokasi umum (mis. "Balai Desa", "Kantor PT")
    digest = int(hashlib.md5((combined or "default").encode("utf-8")).hexdigest()[:6], 16)
    j_lat = ((digest % 200) - 100) * 0.0012
    j_lng = (((digest // 200) % 200) - 100) * 0.0012
    area = where_text.strip()[:48] if where_text.strip() else "Area Umum"
    return area, round(-6.3400 + j_lat, 6), round(106.9200 + j_lng, 6)


def haversine_km(lat1: Optional[float], lon1: Optional[float], lat2: Optional[float], lon2: Optional[float]) -> float:
    if None in (lat1, lon1, lat2, lon2):
        return 999.0
    r = 6371.0
    phi1, phi2 = math.radians(lat1), math.radians(lat2)
    dphi = math.radians(lat2 - lat1)
    dlambda = math.radians(lon2 - lon1)
    a = math.sin(dphi / 2) ** 2 + math.cos(phi1) * math.cos(phi2) * math.sin(dlambda / 2) ** 2
    return 2 * r * math.atan2(math.sqrt(a), math.sqrt(1 - a))
