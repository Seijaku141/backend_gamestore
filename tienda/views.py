import csv

from django.contrib import messages
from django.contrib.auth import login
from django.contrib.auth.decorators import login_required
from django.core.exceptions import PermissionDenied, ValidationError
from django.core.mail import send_mail
from django.core.paginator import Paginator
from django.db import transaction
from django.db.models import Count, Q, Sum
from django.db.models.deletion import ProtectedError
from django.http import Http404, HttpResponse
from django.shortcuts import get_object_or_404, redirect, render
from django.views.decorators.http import require_POST

from . import formatos
from .forms import (
    CompraForm, FiltroHistorialForm, PagoForm, FiltroJuegosForm, FiltroPedidosForm, FiltroReporteForm,
    PerfilForm, RegistroForm, VideojuegoForm,
)
from .models import STOCK_BAJO, Historial, Pedido, Videojuego
from .roles import ADMIN, CLIENTE, VENDEDOR, asignar_rol, es_staff_tienda, rol_de, rol_requerido

STAFF = (ADMIN, VENDEDOR)
COLORES_ESTADO = {"pendiente": "#d4a72c", "pagado": "#3b82f6", "enviado": "#8b5cf6",
                  "entregado": "#16a34a", "cancelado": "#dc2626"}


def paginar(request, datos, por_pagina=9):
    return Paginator(datos, por_pagina).get_page(request.GET.get("page"))


def filtrar_juegos(request, qs):
    """Búsqueda + filtros (plataforma, stock) + orden. Se usa en catálogo e inventario."""
    form = FiltroJuegosForm(request.GET)
    orden = "nombre"
    if form.is_valid():
        d = form.cleaned_data
        if d["q"]:
            qs = qs.filter(Q(nombre__icontains=d["q"]) | Q(descripcion__icontains=d["q"]))
        if d["plataforma"]:
            qs = qs.filter(plataforma=d["plataforma"])
        if d["stock"] == "bajo":
            qs = qs.filter(stock__gt=0, stock__lte=STOCK_BAJO)
        elif d["stock"] == "agotado":
            qs = qs.filter(stock=0)
        orden = d["orden"] or "nombre"
    return form, qs.order_by(orden)


# ───────────── Cuenta: registro, perfil ─────────────

@login_required
def post_login(request):
    return redirect("dashboard" if es_staff_tienda(request.user) else "catalogo")


def registro(request):
    form = RegistroForm(request.POST or None)
    if request.method == "POST" and form.is_valid():
        user = form.save()
        asignar_rol(user, CLIENTE)
        login(request, user)
        messages.success(request, "Cuenta creada. ¡Bienvenido!")
        return redirect("catalogo")
    return render(request, "registration/registro.html", {"form": form})


@login_required
def perfil(request):
    form = PerfilForm(request.POST or None, instance=request.user)
    if request.method == "POST" and form.is_valid():
        form.save()
        messages.success(request, "Perfil actualizado.")
        return redirect("perfil")
    return render(request, "tienda/perfil.html", {"form": form})


# ───────────── Catálogo y compra ─────────────

def catalogo(request):
    form, qs = filtrar_juegos(request, Videojuego.objects.filter(activo=True).select_related("plataforma"))
    return render(request, "tienda/catalogo.html", {"filtros": form, "pagina": paginar(request, qs, 8)})


def juego_detalle(request, pk):
    juego = get_object_or_404(Videojuego.objects.select_related("plataforma"), pk=pk)
    if not juego.activo and not es_staff_tienda(request.user):
        raise Http404
    return render(request, "tienda/juego_detalle.html", {"juego": juego})


@login_required
@require_POST
def comprar(request, pk):
    """Compra directa de un juego. Regla de negocio: no se vende más que el stock disponible."""
    get_object_or_404(Videojuego, pk=pk, activo=True)
    form = CompraForm(request.POST)
    if not form.is_valid():
        messages.error(request, "Indica una cantidad válida (1 a 20).")
        return redirect("juego_detalle", pk=pk)
    cantidad = form.cleaned_data["cantidad"]
    with transaction.atomic():
        juego = Videojuego.objects.select_for_update().get(pk=pk)
        if cantidad > juego.stock:
            messages.error(request, f"Stock insuficiente: quedan {juego.stock} unidades.")
            return redirect("juego_detalle", pk=pk)
        juego.stock -= cantidad
        juego.save(update_fields=["stock"])
        pedido = Pedido.objects.create(
            cliente=request.user, videojuego=juego, cantidad=cantidad, total=juego.precio * cantidad
        )
    Historial.registrar(request.user, "pedido", f"Compra {pedido.codigo}: {cantidad} × {juego.nombre}")

# Funcionalidad adicional: correo automático de confirmación
    if request.user.email:
        send_mail(
            f"Pedido {pedido.codigo} recibido",
            f"Hola {request.user.first_name or request.user.username}, recibimos tu pedido de "
            f"{cantidad} × {juego.nombre} por {formatos.formatear_clp(pedido.total)}.\n\nGracias por comprar en GameStore.",
            None, [request.user.email], fail_silently=True,
        )
    messages.success(request, f"Pedido {pedido.codigo} registrado. Te enviamos la confirmación por correo.")
    return redirect("mis_pedidos")


# ───────────── Pedidos ─────────────

@login_required
def mis_pedidos(request):
    qs = Pedido.objects.filter(cliente=request.user).select_related("videojuego__plataforma")
    return render(request, "tienda/mis_pedidos.html", {"pagina": paginar(request, qs, 8)})


@login_required
def pagar_pedido(request, pk):
    """El cliente confirma el pago de uno de sus pedidos pendientes (pago simulado)."""
    pedido = get_object_or_404(Pedido.objects.select_related("videojuego"), pk=pk, cliente=request.user)
    if pedido.estado != Pedido.Estado.PENDIENTE:
        messages.error(request, f"El pedido {pedido.codigo} no está pendiente de pago.")
        return redirect("mis_pedidos")
    form = PagoForm(request.POST or None)
    if request.method == "POST" and form.is_valid():
        try:
            pedido.cambiar_estado("pagado", request.user, form.cleaned_data["metodo_pago"])
            messages.success(request, f"Pago del pedido {pedido.codigo} confirmado.")
            if request.user.email:
                send_mail(
                    f"Pago confirmado: pedido {pedido.codigo}",
                    f"Recibimos el pago de {formatos.formatear_clp(pedido.total)} "
                    f"({pedido.get_metodo_pago_display()}). Gracias por comprar en GameStore.",
                    None, [request.user.email], fail_silently=True,
                )
        except ValidationError as e:
            messages.error(request, e.messages[0])
        return redirect("mis_pedidos")
    return render(request, "tienda/confirmar_pago.html", {"pedido": pedido, "form": form})


@rol_requerido(*STAFF)
def pedidos(request):
    filtros = FiltroPedidosForm(request.GET)
    qs = Pedido.objects.select_related("cliente", "videojuego__plataforma")
    if filtros.is_valid():
        d = filtros.cleaned_data
        if d["estado"]:
            qs = qs.filter(estado=d["estado"])
        if d["q"]:
            qs = qs.filter(Q(cliente__username__icontains=d["q"]) | Q(videojuego__nombre__icontains=d["q"]))
    return render(request, "tienda/pedidos.html", {"filtros": filtros, "pagina": paginar(request, qs, 10)})


@login_required
@require_POST
def pedido_estado(request, pk):
    pedido = get_object_or_404(Pedido, pk=pk)
    nuevo = request.POST.get("estado", "")
    if not es_staff_tienda(request.user):
        # el cliente solo cancela sus propios pedidos pendientes
        if pedido.cliente_id != request.user.pk or nuevo != "cancelado" or pedido.estado != "pendiente":
            raise PermissionDenied
    try:
        pedido.cambiar_estado(nuevo, request.user)
        messages.success(request, f"Pedido {pedido.codigo}: {pedido.get_estado_display()}.")
    except ValidationError as e:
        messages.error(request, e.messages[0])
    return redirect("pedidos" if es_staff_tienda(request.user) else "mis_pedidos")


# ───────────── Dashboard ─────────────

@rol_requerido(*STAFF)
def dashboard(request):
    ventas = Pedido.objects.exclude(estado__in=["pendiente", "cancelado"])
    indicadores = [
        ("Ingresos", formatos.formatear_clp(ventas.aggregate(t=Sum("total"))["t"] or 0)),
        ("Pedidos pendientes", Pedido.objects.filter(estado="pendiente").count()),
        ("Juegos activos", Videojuego.objects.filter(activo=True).count()),
        ("Stock bajo", Videojuego.objects.filter(activo=True, stock__lte=STOCK_BAJO).count()),
    ]
    por_estado = Pedido.objects.values("estado").annotate(n=Count("id")).order_by("estado")
    etiquetas = dict(Pedido.Estado.choices)
    grafico = {
        "labels": [etiquetas[r["estado"]] for r in por_estado],
        "data": [r["n"] for r in por_estado],
        "colors": [COLORES_ESTADO[r["estado"]] for r in por_estado],
    }
    return render(request, "tienda/dashboard.html", {
        "indicadores": indicadores, "grafico": grafico,
        "recientes": Pedido.objects.select_related("cliente", "videojuego")[:5],
        "actividad": Historial.objects.select_related("usuario")[:6],
    })


# ───────────── Inventario (CRUD de videojuegos) ─────────────

@rol_requerido(*STAFF)
def inventario(request):
    form, qs = filtrar_juegos(request, Videojuego.objects.select_related("plataforma"))
    return render(request, "tienda/inventario.html", {"filtros": form, "pagina": paginar(request, qs, 10)})


@rol_requerido(*STAFF)
def juego_form(request, pk=None):
    juego = get_object_or_404(Videojuego, pk=pk) if pk else None
    form = VideojuegoForm(request.POST or None, instance=juego)
    if request.method == "POST" and form.is_valid():
        obj = form.save()
        Historial.registrar(request.user, "editar" if pk else "crear", f"Videojuego «{obj}» {'modificado' if pk else 'creado'}")
        messages.success(request, f"«{obj.nombre}» guardado.")
        return redirect("inventario")
    return render(request, "tienda/juego_form.html", {"form": form, "titulo": "Editar videojuego" if pk else "Nuevo videojuego"})


@rol_requerido(ADMIN)
def juego_eliminar(request, pk):
    juego = get_object_or_404(Videojuego, pk=pk)
    if request.method == "POST":
        nombre = str(juego)
        try:
            juego.delete()
        except ProtectedError:  # regla de negocio: no borrar juegos con pedidos
            messages.error(request, "Este juego tiene pedidos asociados; desactívalo en vez de eliminarlo.")
            return redirect("inventario")
        Historial.registrar(request.user, "eliminar", f"Videojuego «{nombre}» eliminado")
        messages.success(request, f"«{nombre}» eliminado.")
        return redirect("inventario")
    return render(request, "tienda/confirmar_eliminar.html", {"objeto": juego, "volver": "inventario"})


# ───────────── Reporte e historial ─────────────

@rol_requerido(*STAFF)
def reporte(request):
    filtros = FiltroReporteForm(request.GET)
    qs = Pedido.objects.none()
    if filtros.is_valid():
        d = filtros.cleaned_data
        qs = Pedido.objects.select_related("cliente", "videojuego__plataforma")
        if d["desde"]:
            qs = qs.filter(creado__date__gte=d["desde"])
        if d["hasta"]:
            qs = qs.filter(creado__date__lte=d["hasta"])
        if d["estado"]:
            qs = qs.filter(estado=d["estado"])
    total = qs.exclude(estado="cancelado").aggregate(t=Sum("total"))["t"] or 0

    if request.GET.get("formato") == "csv":  # exporta exactamente lo que muestra la pantalla
        resp = HttpResponse(content_type="text/csv; charset=utf-8")
        resp["Content-Disposition"] = 'attachment; filename="reporte_ventas.csv"'
        resp.write("﻿")
        w = csv.writer(resp)
        w.writerow(["Pedido", "Fecha", "Cliente", "Videojuego", "Plataforma", "Cantidad", "Total", "Estado"])
        for p in qs:
            w.writerow([p.codigo, p.creado.strftime("%d/%m/%Y %H:%M"), p.cliente.username, p.videojuego.nombre,
                        p.videojuego.plataforma, p.cantidad, p.total, p.get_estado_display()])
        w.writerow(["", "", "", "", "", "Total (sin cancelados)", total, ""])
        return resp

    params = request.GET.copy()
    for k in ("page", "formato"):
        params.pop(k, None)
    return render(request, "tienda/reporte.html", {
        "filtros": filtros, "pagina": paginar(request, qs, 20), "total": total, "params": params.urlencode(),
    })


@rol_requerido(*STAFF)
def historial(request):
    """El administrador ve todo; el vendedor solo sus propias acciones."""
    filtros = FiltroHistorialForm(request.GET)
    qs = Historial.objects.select_related("usuario")
    if rol_de(request.user) != ADMIN:
        qs = qs.filter(usuario=request.user)
    if filtros.is_valid():
        d = filtros.cleaned_data
        if d["accion"]:
            qs = qs.filter(accion=d["accion"])
        if d["q"]:
            qs = qs.filter(Q(descripcion__icontains=d["q"]) | Q(usuario__username__icontains=d["q"]))
    return render(request, "tienda/historial.html", {"filtros": filtros, "pagina": paginar(request, qs, 15)})
