from django.contrib import messages
from django.contrib.auth import login
from django.contrib.auth.views import LoginView, LogoutView
from django.shortcuts import redirect, render
from django.urls import reverse_lazy

from contas.forms import CadastroForm


def cadastro(request):
    if request.user.is_authenticated:
        return redirect("viagens:lista")

    if request.method == "POST":
        formulario = CadastroForm(request.POST)
        if formulario.is_valid():
            usuario = formulario.save()
            login(request, usuario)
            messages.success(request, "Conta criada! Bem-vindo ao fast Traveller.")
            return redirect("viagens:lista")
        messages.error(request, "Confira os campos destacados abaixo.")
    else:
        formulario = CadastroForm()

    return render(request, "contas/cadastro.html", {"formulario": formulario})


class EntrarView(LoginView):
    template_name = "contas/login.html"
    redirect_authenticated_user = True

    def form_invalid(self, form):
        messages.error(self.request, "Usuário ou senha incorretos.")
        return super().form_invalid(form)


class SairView(LogoutView):
    next_page = reverse_lazy("home")
