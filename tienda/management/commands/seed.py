"""Carga datos de demostración: roles, usuarios de prueba, catálogo y pedidos.  Uso: python manage.py seed"""
import random
from datetime import timedelta

from django.contrib.auth.models import User
from django.core.management.base import BaseCommand
from django.utils import timezone

from tienda.models import Historial, Pedido, Plataforma, Videojuego
from tienda.roles import ADMIN, CLIENTE, VENDEDOR, asignar_rol

USUARIOS = [
    ("admin", "admin12345", ADMIN, "Ana", "Admin"),
    ("vendedor", "vendedor12345", VENDEDOR, "Vicente", "Vargas"),
    ("cliente", "cliente12345", CLIENTE, "Camila", "Contreras"),
    ("cliente2", "cliente12345", CLIENTE, "Diego", "Rojas"),
]

JUEGOS = [  # nombre, plataforma, precio CLP, stock, descripción
    ("The Legend of Zelda: Tears of the Kingdom", "Nintendo Switch", 59990, 14, "Aventura abierta por Hyrule, sus cielos y profundidades."),
    ("Super Mario Bros. Wonder", "Nintendo Switch", 49990, 20, "Plataformas 2D con transformaciones sorprendentes."),
    ("Mario Kart 8 Deluxe", "Nintendo Switch", 49990, 25, "Carreras para toda la familia."),
    ("God of War Ragnarök", "PlayStation 5", 54990, 12, "Kratos y Atreus frente al fin de los tiempos."),
    ("Astro Bot", "PlayStation 5", 59990, 10, "Plataformas encantadoras para el control DualSense."),
    ("Marvel's Spider-Man 2", "PlayStation 5", 49990, 3, "Dos Spider-Man en una Nueva York enorme."),
    ("Forza Horizon 5", "Xbox Series X", 39990, 16, "Carreras de mundo abierto por México."),
    ("Halo Infinite", "Xbox Series X", 29990, 2, "El Jefe Maestro regresa en una campaña abierta."),
    ("Starfield", "Xbox Series X", 54990, 0, "Rol espacial con cientos de planetas."),
    ("Baldur's Gate 3", "PC", 44990, 22, "Rol por turnos basado en Dungeons & Dragons."),
    ("Hades", "PC", 17990, 27, "Roguelike de acción con una historia que avanza en cada intento."),
    ("Stardew Valley", "PC", 9990, 40, "Cultiva, pesca y construye la granja de tus sueños."),
]


class Command(BaseCommand):
    help = "Carga usuarios de prueba, catálogo y pedidos de ejemplo."

    def handle(self, *args, **options):
        usuarios = {}
        for username, clave, rol, nombre, apellido in USUARIOS:
            user, creado = User.objects.get_or_create(
                username=username,
                defaults={"first_name": nombre, "last_name": apellido, "email": f"{username}@gamestore.local"},
            )
            if creado:
                user.set_password(clave)
                user.is_superuser = rol == ADMIN
                user.save()
            asignar_rol(user, rol)
            usuarios[username] = user

        plataformas = {}
        for nombre, plat, precio, stock, desc in JUEGOS:
            if plat not in plataformas:
                plataformas[plat] = Plataforma.objects.get_or_create(nombre=plat)[0]
            Videojuego.objects.get_or_create(
                nombre=nombre, plataforma=plataformas[plat],
                defaults={"precio": precio, "stock": stock, "descripcion": desc},
            )

        if not Pedido.objects.exists():
            azar = random.Random(7)
            juegos = list(Videojuego.objects.filter(stock__gt=3))
            estados = ["pendiente", "pagado", "pagado", "enviado", "entregado", "entregado", "cancelado"]
            for _ in range(18):
                juego, cantidad = azar.choice(juegos), azar.randint(1, 2)
                pedido = Pedido.objects.create(
                    cliente=azar.choice([usuarios["cliente"], usuarios["cliente2"]]), videojuego=juego,
                    cantidad=cantidad, total=juego.precio * cantidad, estado=azar.choice(estados),
                )
                Pedido.objects.filter(pk=pedido.pk).update(creado=timezone.now() - timedelta(days=azar.randint(0, 29)))
                Historial.registrar(pedido.cliente, "pedido", f"Compra {pedido.codigo}: {cantidad} × {juego.nombre}")

        self.stdout.write(self.style.SUCCESS("Datos de demostración cargados."))
