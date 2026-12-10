from django import template

from tienda.formatos import formatear_clp

register = template.Library()


@register.filter
def clp(valor):
    return formatear_clp(valor)


@register.simple_tag(takes_context=True)
def qs(context, **kwargs):
    """Devuelve la query string actual reemplazando/agregando parámetros (para paginación)."""
    params = context["request"].GET.copy()
    for clave, valor in kwargs.items():
        params[clave] = valor
    return params.urlencode()
