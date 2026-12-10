from django.contrib import admin

from .models import Historial, Pedido, Plataforma, Videojuego

admin.site.register(Plataforma)
admin.site.register(Videojuego)
admin.site.register(Pedido)
admin.site.register(Historial)
