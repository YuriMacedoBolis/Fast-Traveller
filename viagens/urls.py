from django.urls import path

from viagens import views

app_name = "viagens"

urlpatterns = [
    path("viagens/", views.lista, name="lista"),
    path("viagens/nova/", views.nova, name="nova"),
    path("viagens/<int:pk>/", views.detalhe, name="detalhe"),
    path("viagens/<int:pk>/editar/", views.editar, name="editar"),
    path("viagens/<int:pk>/excluir/", views.excluir, name="excluir"),
    path("viagens/<int:pk>/atracoes/", views.adicionar_atracao, name="adicionar_atracao"),
    path(
        "viagens/<int:pk>/atracoes/<int:atracao_id>/remover/",
        views.remover_atracao,
        name="remover_atracao",
    ),
    path("viagens/<int:pk>/relatorio/", views.relatorio, name="relatorio"),
    path("viagens/<int:pk>/relatorio.csv", views.relatorio_csv, name="relatorio_csv"),
]
