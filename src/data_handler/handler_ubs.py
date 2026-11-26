import pandas as pd
from math import radians, sin, cos, sqrt, atan2
from pathlib import Path
import urllib.parse
import requests

BASE_DIR = Path(__file__).resolve().parents[1]
CSV_PATH = BASE_DIR / "data" / "processed" / "ubs.csv"


def haversine(lat1, lon1, lat2, lon2):
    R = 6371.0
    lat1, lon1, lat2, lon2 = map(radians, [lat1, lon1, lat2, lon2])
    dlat = lat2 - lat1
    dlon = lon2 - lon1
    a = sin(dlat / 2) ** 2 + cos(lat1) * cos(lat2) * sin(dlon / 2) ** 2
    a = max(0.0, min(1.0, a))
    return R * 2 * atan2(sqrt(a), sqrt(1 - a))


def carregar_ibge():
    try:
        r = requests.get(
            "https://servicodados.ibge.gov.br/api/v1/localidades/municipios",
            timeout=10
        ).json()
        return {str(m["id"])[:6]: m["nome"] for m in r}
    except:
        return {}

IBGE_MUNICIPIOS = carregar_ibge()

BRASIL_LAT_MIN, BRASIL_LAT_MAX = -33.75, 5.27
BRASIL_LON_MIN, BRASIL_LON_MAX = -73.99, -28.65

def coordenadas_no_brasil(lat: float, lon: float) -> bool:
    return (BRASIL_LAT_MIN <= lat <= BRASIL_LAT_MAX and
            BRASIL_LON_MIN <= lon <= BRASIL_LON_MAX)


def proximas_ubs(user_lat: float, user_lon: float, precisao: float = None) -> str:
    try:
        user_lat = float(user_lat)
        user_lon = float(user_lon)
    except (TypeError, ValueError):
        return None

    corrigido = _corrigir_coordenadas(user_lat, user_lon)
    if corrigido is None:
        return None
    user_lat, user_lon = corrigido

    if not CSV_PATH.exists():
        return "❌ Base de dados de UBS não encontrada. Tente novamente mais tarde."

    df = pd.read_csv(CSV_PATH, sep=";", encoding="utf-8", dtype=str)

    coordenadas_validas = []
    for _, row in df.iterrows():
        lat = _converter_coordenada(row.get("LATITUDE"))
        lon = _converter_coordenada(row.get("LONGITUDE"))
        if lat is None or lon is None:
            continue
        corrigidas = _corrigir_coordenadas(lat, lon)
        if corrigidas is not None:
            coordenadas_validas.append((row, corrigidas[0], corrigidas[1]))

    if not coordenadas_validas:
        return "❌ Nenhuma UBS com coordenadas válidas foi encontrada."

    resultados = []
    for row, lat, lon in coordenadas_validas:
        distancia = haversine(user_lat, user_lon, lat, lon)
        resultados.append((distancia, lat, lon, row))

    resultados.sort(key=lambda item: (item[0], str(item[3].get("CNES", ""))))
    top3 = resultados[:3]

    medalhas = ["🥇", "🥈", "🥉"]
    texto = "🏥 <b>UBSs mais próximas:</b>\n\n"
    if precisao is not None:
        try:
            precisao_metros = float(precisao)
            if precisao_metros > 0:
                texto += f"📡 Precisão aproximada do GPS: {precisao_metros:.0f} m\n\n"
        except (TypeError, ValueError):
            pass

    for i, (distancia, lat, lon, row) in enumerate(top3, 1):
        nome = str(row.get("NOME", "UBS")).strip().title()
        endereco = str(row.get("LOGRADOURO", "")).strip().title()
        bairro = str(row.get("BAIRRO", "")).strip().title()
        ibge = str(row.get("IBGE", "")).strip()
        cidade = IBGE_MUNICIPIOS.get(ibge, "").title()
        medalha = medalhas[i - 1]
        label = " — mais próxima" if i == 1 else ""

        texto += f"{medalha}<b>{nome}</b>{label}\n"
        if endereco and endereco != "Nan":
            texto += f"    {endereco}"
            if bairro and bairro != "Nan":
                texto += f", {bairro}"
            if cidade:
                texto += f", {cidade}"
            texto += "\n"
        if distancia < 1:
            texto += f"    📏 Aproximadamente {distancia * 1000:.0f} metros\n"
        else:
            texto += f"    📏 Aproximadamente {distancia:.1f} km\n"
        texto += f'    <a href="https://www.google.com/maps/dir/?api=1&destination={lat:.6f},{lon:.6f}&travelmode=driving">📍 Traçar rota no Google Maps</a>\n'
        texto += "\n"

    return texto.strip()


def cep_para_coords(cep: str):
    """Converte CEP em (lat, lon) via ViaCEP + Nominatim. Retorna None se falhar."""
    cep = cep.replace("-", "").strip()

    try:
        via = requests.get(f"https://viacep.com.br/ws/{cep}/json/", timeout=5).json()
        if via.get("erro"):
            return None

        logradouro = via.get("logradouro", "")
        bairro = via.get("bairro", "")
        localidade = via.get("localidade", "")
        uf = via.get("uf", "")

        queries = []

        queries.append(f"{cep}, Brasil")

        partes = [p for p in [logradouro, bairro, localidade, uf] if p.strip()]
        if len(partes) >= 2:
            queries.append(", ".join(partes) + ", Brasil")

        queries.append(f"{localidade}, {uf}, Brasil")

        for q in queries:
            nominatim = requests.get(
                "https://nominatim.openstreetmap.org/search",
                params={"q": q, "format": "json", "limit": 1},
                headers={"User-Agent": "VacinaBrasilBot/1.0"},
                timeout=5
            ).json()
            if nominatim:
                return float(nominatim[0]["lat"]), float(nominatim[0]["lon"])

        return None

    except Exception:
        return None


def _converter_coordenada(valor):
    if valor is None:
        return None
    texto = str(valor).strip().replace(" ", "")
    if not texto or texto.lower() == "nan":
        return None
    texto = texto.replace(".", "") if texto.count(".") > 1 else texto
    texto = texto.replace(",", ".")
    try:
        return float(texto)
    except (TypeError, ValueError):
        return None


def _corrigir_coordenadas(lat, lon):
    """Corrige coordenadas trocadas e rejeita valores fora do Brasil."""
    if coordenadas_no_brasil(lat, lon):
        return lat, lon
    if coordenadas_no_brasil(lon, lat):
        return lon, lat
    return None