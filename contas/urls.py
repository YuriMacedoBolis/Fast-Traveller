from django.urls import path

from contas.views import EntrarView, SairView, cadastro

urlpatterns = [
    path("login/", EntrarView.as_view(), name="login"),
    path("logout/", SairView.as_view(), name="logout"),
    path("cadastro/", cadastro, name="cadastro"),
]
