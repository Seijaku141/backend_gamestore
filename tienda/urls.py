from django.contrib.auth import views as auth
from django.urls import path, reverse_lazy

from . import views
from .forms import ClaveForm, LoginForm

urlpatterns = [
    # cuenta
    path("ingresar/", auth.LoginView.as_view(template_name="registration/login.html", authentication_form=LoginForm,
                                             redirect_authenticated_user=True), name="login"),
    path("salir/", auth.LogoutView.as_view(), name="logout"),
    path("registro/", views.registro, name="registro"),
    path("bienvenido/", views.post_login, name="post_login"),
    path("perfil/", views.perfil, name="perfil"),
    path("perfil/clave/", auth.PasswordChangeView.as_view(template_name="tienda/cambiar_clave.html", form_class=ClaveForm,
                                                          success_url=reverse_lazy("perfil")), name="cambiar_clave"),
    # tienda
    path("", views.catalogo, name="catalogo"),
    path("juego/<int:pk>/", views.juego_detalle, name="juego_detalle"),
    path("juego/<int:pk>/comprar/", views.comprar, name="comprar"),
    path("mis-pedidos/", views.mis_pedidos, name="mis_pedidos"),
    path("mis-pedidos/<int:pk>/pagar/", views.pagar_pedido, name="pagar_pedido"),
    # panel interno
    path("panel/", views.dashboard, name="dashboard"),
    path("pedidos/", views.pedidos, name="pedidos"),
    path("pedidos/<int:pk>/estado/", views.pedido_estado, name="pedido_estado"),
    path("inventario/", views.inventario, name="inventario"),
    path("inventario/nuevo/", views.juego_form, name="juego_crear"),
    path("inventario/<int:pk>/editar/", views.juego_form, name="juego_editar"),
    path("inventario/<int:pk>/eliminar/", views.juego_eliminar, name="juego_eliminar"),
    path("reporte/", views.reporte, name="reporte"),
    path("historial/", views.historial, name="historial"),
]
