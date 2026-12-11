import hashlib

import requests
from django.conf import settings
from django.core.cache import cache

URL_GEOCODE = "https://api.geoapify.com/v1/geocode/search"
URL_PLACES = "https://api.geoapify.com/v2/places"


def _chave_cache(texto):
    return "geoapify:" + hashlib.sha256(texto.encode("utf-8")).hexdigest()


class ErroServicoExterno(Exception):
    pass


class DestinoNaoEncontrado(Exception):
    pass


def _buscar_na_api(url, parametros):
    if not settings.GEOAPIFY_API_KEY:
        raise ErroServicoExterno("A busca de atrações não está configurada.")

    try:
        resposta = requests.get(
            url,
            params=parametros,
            headers={"x-api-key": settings.GEOAPIFY_API_KEY},
            timeout=settings.GEOAPIFY_TIMEOUT,
        )
    except requests.Timeout:
        raise ErroServicoExterno("A busca demorou demais para responder.")
    except requests.RequestException:
        raise ErroServicoExterno("Não foi possível conectar ao serviço de busca.")

    if resposta.status_code == 429:
        raise ErroServicoExterno("Limite de consultas atingido. Tente mais tarde.")
    if resposta.status_code != 200:
        raise ErroServicoExterno("O serviço de busca está indisponível.")

    try:
        return resposta.json()
    except ValueError:
        raise ErroServicoExterno("O serviço de busca retornou dados inválidos.")


def geocodificar(destino):
    destino = (destino or "").strip()
    if not destino:
        raise DestinoNaoEncontrado("Informe um destino.")

    chave = _chave_cache("geocode:" + destino.lower())
    guardado = cache.get(chave)
    if guardado:
        return guardado

    dados = _buscar_na_api(
        URL_GEOCODE,
        {
            "text": destino,
            "type": "city",
            "lang": "pt",
            "limit": 1,
            "filter": "countrycode:br",
            "format": "json",
        },
    )

    resultados = dados.get("results") or []
    if not resultados:
        raise DestinoNaoEncontrado("Não encontramos esse destino.")

    primeiro = resultados[0]
    local = {"lat": primeiro["lat"], "lon": primeiro["lon"]}
    cache.set(chave, local, settings.GEOAPIFY_CACHE_TTL)
    return local


def buscar_lugares(lat, lon, categorias, limite=20):
    if not categorias:
        return []

    categorias_texto = ",".join(sorted(categorias))
    raio = settings.GEOAPIFY_RAIO_PADRAO_M

    chave = _chave_cache(f"places:{lat}:{lon}:{categorias_texto}:{limite}")
    guardado = cache.get(chave)
    if guardado is not None:
        return guardado

    dados = _buscar_na_api(
        URL_PLACES,
        {
            "categories": categorias_texto,
            "filter": f"circle:{lon},{lat},{raio}",
            "bias": f"proximity:{lon},{lat}",
            "limit": limite,
            "lang": "pt",
        },
    )

    lugares = []
    for item in dados.get("features") or []:
        propriedades = item.get("properties") or {}
        nome = propriedades.get("name")
        if not nome:
            continue
        lugares.append(
            {
                "nome": nome[:255],
                "endereco": (propriedades.get("address_line2") or "")[:255],
                "categorias": propriedades.get("categories") or [],
                "api_external_id": propriedades.get("place_id") or "",
                "distancia": propriedades.get("distance"),
            }
        )

    cache.set(chave, lugares, settings.GEOAPIFY_CACHE_TTL)
    return lugares
