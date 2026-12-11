import csv

from django.contrib import messages
from django.contrib.auth.decorators import login_required
from django.http import HttpResponse
from django.shortcuts import get_object_or_404, redirect, render

from viagens.forms import ViagemForm
from viagens.models import AtracaoViagem, Categoria, Viagem
from viagens.services.geoapify import DestinoNaoEncontrado
from viagens.services.sugestoes import calcular_relatorio, obter_sugestoes


@login_required
def lista(request):
    viagens = Viagem.objects.filter(usuario=request.user)

    destino = request.GET.get("destino", "").strip()
    data_apos = request.GET.get("data_apos", "").strip()
    orcamento_min = request.GET.get("orcamento_min", "").strip()

    if destino:
        viagens = viagens.filter(destino__icontains=destino)
    if data_apos:
        viagens = viagens.filter(data_inicio__gte=data_apos)
    if orcamento_min:
        viagens = viagens.filter(orcamento_total__gte=orcamento_min)

    contexto = {
        "viagens": viagens,
        "destino": destino,
        "data_apos": data_apos,
        "orcamento_min": orcamento_min,
        "tem_filtro": bool(destino or data_apos or orcamento_min),
    }
    return render(request, "viagens/lista.html", contexto)


@login_required
def nova(request):
    if request.method == "POST":
        formulario = ViagemForm(request.POST)
        if formulario.is_valid():
            viagem = formulario.save(commit=False)
            viagem.usuario = request.user
            viagem.save()
            messages.success(request, "Viagem criada! Agora monte o roteiro.")
            return redirect("viagens:detalhe", pk=viagem.pk)
        messages.error(request, "Confira os campos destacados abaixo.")
    else:
        formulario = ViagemForm()

    return render(request, "viagens/formulario.html", {"formulario": formulario})


@login_required
def editar(request, pk):
    viagem = get_object_or_404(Viagem, pk=pk, usuario=request.user)

    if request.method == "POST":
        formulario = ViagemForm(request.POST, instance=viagem)
        if formulario.is_valid():
            formulario.save()
            messages.success(request, "Viagem atualizada.")
            return redirect("viagens:detalhe", pk=viagem.pk)
        messages.error(request, "Confira os campos destacados abaixo.")
    else:
        formulario = ViagemForm(instance=viagem)

    return render(
        request, "viagens/formulario.html", {"formulario": formulario, "viagem": viagem}
    )


@login_required
def excluir(request, pk):
    viagem = get_object_or_404(Viagem, pk=pk, usuario=request.user)

    if request.method == "POST":
        viagem.delete()
        messages.success(request, "Viagem excluída.")
        return redirect("viagens:lista")

    return render(request, "viagens/confirmar_exclusao.html", {"viagem": viagem})


@login_required
def detalhe(request, pk):
    viagem = get_object_or_404(Viagem, pk=pk, usuario=request.user)
    categorias = Categoria.objects.all()
    selecionadas = request.GET.getlist("categoria")

    try:
        resultado = obter_sugestoes(viagem, selecionadas)
    except DestinoNaoEncontrado as erro:
        resultado = {"fonte": "local", "sugestoes": [], "aviso": str(erro)}

    contexto = {
        "viagem": viagem,
        "atracoes": viagem.atracoes.select_related("categoria"),
        "categorias": categorias,
        "selecionadas": selecionadas,
        "sugestoes": resultado["sugestoes"],
        "fonte": resultado["fonte"],
        "aviso": resultado["aviso"],
    }
    return render(request, "viagens/detalhe.html", contexto)


def _numero(valor, padrao):
    return (valor or padrao).replace(",", ".")


@login_required
def adicionar_atracao(request, pk):
    viagem = get_object_or_404(Viagem, pk=pk, usuario=request.user)

    if request.method == "POST":
        categoria = get_object_or_404(Categoria, slug=request.POST.get("categoria"))
        AtracaoViagem.objects.create(
            viagem=viagem,
            categoria=categoria,
            nome=request.POST.get("nome", "")[:255],
            endereco=request.POST.get("endereco", "")[:255],
            custo_estimado=_numero(request.POST.get("custo_estimado"), "0"),
            tempo_estimado_horas=_numero(request.POST.get("tempo_estimado_horas"), "1"),
            api_external_id=request.POST.get("api_external_id", "")[:255],
        )
        messages.success(request, "Atração adicionada ao roteiro.")

    return redirect("viagens:detalhe", pk=viagem.pk)


@login_required
def remover_atracao(request, pk, atracao_id):
    viagem = get_object_or_404(Viagem, pk=pk, usuario=request.user)

    if request.method == "POST":
        AtracaoViagem.objects.filter(pk=atracao_id, viagem=viagem).delete()
        messages.success(request, "Atração removida do roteiro.")

    return redirect("viagens:detalhe", pk=viagem.pk)


@login_required
def relatorio(request, pk):
    viagem = get_object_or_404(Viagem, pk=pk, usuario=request.user)
    dados = calcular_relatorio(viagem)

    nomes = dict(Categoria.objects.values_list("slug", "nome"))
    total = dados["custo_total_estimado"]

    linhas = []
    for slug, valor in dados["gastos_por_categoria"].items():
        linhas.append(
            {
                "nome": nomes.get(slug, slug),
                "valor": valor,
                "percentual": round(float(valor) / float(total) * 100) if total else 0,
            }
        )
    linhas.sort(key=lambda linha: linha["valor"], reverse=True)

    contexto = {
        "viagem": viagem,
        "dados": dados,
        "linhas": linhas,
        "atracoes": viagem.atracoes.select_related("categoria"),
    }
    return render(request, "viagens/relatorio.html", contexto)


@login_required
def relatorio_csv(request, pk):
    viagem = get_object_or_404(Viagem, pk=pk, usuario=request.user)

    resposta = HttpResponse(content_type="text/csv; charset=utf-8")
    resposta["Content-Disposition"] = f'attachment; filename="roteiro-{viagem.pk}.csv"'
    resposta.write("\ufeff")

    escritor = csv.writer(resposta, delimiter=";")
    escritor.writerow(["Atracao", "Categoria", "Custo (R$)", "Tempo (h)", "Endereco"])

    for atracao in viagem.atracoes.select_related("categoria"):
        escritor.writerow(
            [
                atracao.nome,
                atracao.categoria.nome,
                atracao.custo_estimado,
                atracao.tempo_estimado_horas,
                atracao.endereco,
            ]
        )

    escritor.writerow([])
    escritor.writerow(["Destino", viagem.destino])
    escritor.writerow(["Orcamento total", viagem.orcamento_total])
    escritor.writerow(["Custo estimado", viagem.custo_total_estimado])
    escritor.writerow(["Saldo restante", viagem.saldo_restante])
    escritor.writerow(["Tempo total (h)", viagem.tempo_total_estimado])

    return resposta
