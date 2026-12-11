from decimal import Decimal

from viagens.models import AtracaoViagem, Categoria
from viagens.services.geoapify import (
    ErroServicoExterno,
    buscar_lugares,
    geocodificar,
)


def _achar_categoria(tipos_do_lugar, categorias):
    for categoria in categorias:
        for prefixo in categoria.lista_geoapify:
            for tipo in tipos_do_lugar:
                if tipo.startswith(prefixo):
                    return categoria
    return None


def _sugestoes_do_banco(viagem, categorias):
    atracoes = (
        AtracaoViagem.objects.filter(viagem__destino__iexact=viagem.destino)
        .exclude(viagem=viagem)
        .filter(categoria__in=categorias)
        .select_related("categoria")[:20]
    )

    saldo = viagem.saldo_restante
    return [
        {
            "nome": atracao.nome,
            "endereco": atracao.endereco,
            "categoria": atracao.categoria.slug,
            "categoria_nome": atracao.categoria.nome,
            "custo_estimado": atracao.custo_estimado,
            "tempo_estimado_horas": atracao.tempo_estimado_horas,
            "api_external_id": atracao.api_external_id,
            "cabe_no_orcamento": atracao.custo_estimado <= saldo,
        }
        for atracao in atracoes
    ]


def obter_sugestoes(viagem, slugs=None):
    categorias = list(Categoria.objects.all())
    if slugs:
        categorias = [c for c in categorias if c.slug in slugs]

    if not categorias:
        return {"fonte": "local", "sugestoes": [], "aviso": ""}

    try:
        if viagem.destino_lat is None:
            local = geocodificar(viagem.destino)
            viagem.destino_lat = local["lat"]
            viagem.destino_lon = local["lon"]
            viagem.save()

        tipos = []
        for categoria in categorias:
            tipos.extend(categoria.lista_geoapify)

        lugares = buscar_lugares(viagem.destino_lat, viagem.destino_lon, tipos)
    except ErroServicoExterno as erro:
        return {
            "fonte": "local",
            "sugestoes": _sugestoes_do_banco(viagem, categorias),
            "aviso": str(erro),
        }

    saldo = viagem.saldo_restante
    ja_no_roteiro = set(viagem.atracoes.values_list("api_external_id", flat=True))

    sugestoes = []
    for lugar in lugares:
        if lugar["api_external_id"] in ja_no_roteiro:
            continue
        categoria = _achar_categoria(lugar["categorias"], categorias)
        if categoria is None:
            continue
        sugestoes.append(
            {
                "nome": lugar["nome"],
                "endereco": lugar["endereco"],
                "categoria": categoria.slug,
                "categoria_nome": categoria.nome,
                "custo_estimado": categoria.custo_medio,
                "tempo_estimado_horas": categoria.tempo_medio_horas,
                "api_external_id": lugar["api_external_id"],
                "cabe_no_orcamento": categoria.custo_medio <= saldo,
            }
        )

    return {"fonte": "externa", "sugestoes": sugestoes, "aviso": ""}


def calcular_relatorio(viagem):
    atracoes = list(viagem.atracoes.select_related("categoria"))

    gastos = {}
    for atracao in atracoes:
        slug = atracao.categoria.slug
        gastos[slug] = gastos.get(slug, Decimal("0.00")) + atracao.custo_estimado

    custo_total = sum(gastos.values(), Decimal("0.00"))

    return {
        "viagem_id": viagem.pk,
        "destino": viagem.destino,
        "orcamento_total": viagem.orcamento_total,
        "custo_total_estimado": custo_total,
        "saldo_restante": viagem.orcamento_total - custo_total,
        "total_atracoes": len(atracoes),
        "gastos_por_categoria": gastos,
    }
