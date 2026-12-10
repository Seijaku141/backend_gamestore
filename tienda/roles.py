"""Roles basados en grupos de Django.

Administrador: todo (incluye eliminar y ver todo el historial).
Vendedor: inventario, pedidos y reportes.
Cliente: comprar y ver sus pedidos.
"""
from functools import wraps

from django.contrib.auth.decorators import login_required
from django.contrib.auth.models import Group
from django.core.exceptions import PermissionDenied

ADMIN, VENDEDOR, CLIENTE = "Administrador", "Vendedor", "Cliente"
ROLES = [ADMIN, VENDEDOR, CLIENTE]


def rol_de(user):
    if not user.is_authenticated:
        return None
    if user.is_superuser:
        return ADMIN
    return user.groups.filter(name__in=ROLES).values_list("name", flat=True).first() or CLIENTE


def es_staff_tienda(user):
    return rol_de(user) in (ADMIN, VENDEDOR)


def asignar_rol(user, rol):
    grupos = {n: Group.objects.get_or_create(name=n)[0] for n in ROLES}
    user.groups.remove(*grupos.values())
    user.groups.add(grupos[rol])
    user.is_staff = rol == ADMIN  # permite entrar a /admin/ (asignar roles desde ahí)
    user.save(update_fields=["is_staff"])


def rol_requerido(*roles):
    """Exige sesión y rol permitido; si no, 403 (también al escribir la URL a mano)."""

    def decorador(vista):
        @wraps(vista)
        def envoltura(request, *args, **kwargs):
            if rol_de(request.user) not in roles:
                raise PermissionDenied
            return vista(request, *args, **kwargs)

        return login_required(envoltura)

    return decorador


def contexto_roles(request):
    return {"rol": rol_de(request.user), "es_admin": rol_de(request.user) == ADMIN,
            "es_staff_tienda": es_staff_tienda(request.user)}
