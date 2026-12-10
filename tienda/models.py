from django.contrib.auth.models import User
from django.core.exceptions import ValidationError
from django.core.validators import MinValueValidator
from django.db import models, transaction
from django.db.models import F
from django.utils import timezone

STOCK_BAJO = 3


class Plataforma(models.Model):
    nombre = models.CharField(max_length=60, unique=True)

    class Meta:
        ordering = ["nombre"]

    def __str__(self):
        return self.nombre


class Videojuego(models.Model):
    nombre = models.CharField(max_length=120)
    plataforma = models.ForeignKey(Plataforma, on_delete=models.PROTECT, related_name="videojuegos")
    precio = models.PositiveIntegerField("Precio (CLP)", validators=[MinValueValidator(1)])
    stock = models.PositiveIntegerField(default=0)
    descripcion = models.TextField("Descripción", blank=True)
    activo = models.BooleanField(default=True, help_text="Los juegos inactivos no aparecen en el catálogo.")

    class Meta:
        ordering = ["nombre"]
        constraints = [models.UniqueConstraint(fields=["nombre", "plataforma"], name="juego_unico_por_plataforma")]

    def __str__(self):
        return f"{self.nombre} ({self.plataforma})"

    @property
    def stock_bajo(self):
        return 0 < self.stock <= STOCK_BAJO

    @property
    def tono(self):
        return ((self.pk or 0) * 47) % 360

    @property
    def iniciales(self):
        return "".join(p[0] for p in self.nombre.split()[:2]).upper()


class Pedido(models.Model):
    class Estado(models.TextChoices):
        PENDIENTE = "pendiente", "Pendiente"
        PAGADO = "pagado", "Pagado"
        ENVIADO = "enviado", "Enviado"
        ENTREGADO = "entregado", "Entregado"
        CANCELADO = "cancelado", "Cancelado"

    class MetodoPago(models.TextChoices):
        TARJETA = "tarjeta", "Tarjeta"
        TRANSFERENCIA = "transferencia", "Transferencia"
        EFECTIVO = "efectivo", "Efectivo en tienda"

    # Regla de negocio: flujo permitido entre estados
    FLUJO = {
        "pendiente": ["pagado", "cancelado"],
        "pagado": ["enviado", "cancelado"],
        "enviado": ["entregado"],
        "entregado": [],
        "cancelado": [],
    }

    cliente = models.ForeignKey(User, on_delete=models.PROTECT, related_name="pedidos")
    videojuego = models.ForeignKey(Videojuego, on_delete=models.PROTECT, related_name="pedidos")
    cantidad = models.PositiveIntegerField(validators=[MinValueValidator(1)])
    total = models.PositiveIntegerField()
    estado = models.CharField(max_length=12, choices=Estado.choices, default=Estado.PENDIENTE)
    creado = models.DateTimeField(auto_now_add=True)
    metodo_pago = models.CharField(max_length=15, choices=MetodoPago.choices, blank=True)
    pagado_en = models.DateTimeField(null=True, blank=True)

    class Meta:
        ordering = ["-creado"]

    @property
    def codigo(self):
        return f"GS-{self.pk:05d}"

    def siguientes_estados(self):
        etiquetas = dict(self.Estado.choices)
        return [(e, etiquetas[e]) for e in self.FLUJO[self.estado]]

    @transaction.atomic
    def cambiar_estado(self, nuevo, usuario, metodo_pago=""):
        if nuevo not in [e for e, _ in self.siguientes_estados()]:
            raise ValidationError(f"No se puede pasar de «{self.get_estado_display()}» a «{nuevo}».")
        if nuevo == self.Estado.CANCELADO:  # cancelar devuelve el stock
            Videojuego.objects.filter(pk=self.videojuego_id).update(stock=F("stock") + self.cantidad)
        anterior = self.get_estado_display()
        campos = ["estado"]
        if nuevo == self.Estado.PAGADO:  # deja constancia del pago
            self.pagado_en = timezone.now()
            self.metodo_pago = metodo_pago or self.metodo_pago
            campos += ["pagado_en", "metodo_pago"]
        self.estado = nuevo
        self.save(update_fields=campos)
        Historial.registrar(usuario, "estado", f"Pedido {self.codigo}: {anterior} → {self.get_estado_display()}")


class Historial(models.Model):
    ACCIONES = [("crear", "Creación"), ("editar", "Modificación"), ("eliminar", "Eliminación"),
                ("estado", "Cambio de estado"), ("pedido", "Compra")]

    usuario = models.ForeignKey(User, on_delete=models.SET_NULL, null=True, blank=True, related_name="historial")
    accion = models.CharField(max_length=10, choices=ACCIONES)
    descripcion = models.CharField(max_length=255)
    fecha = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["-fecha", "-id"]

    @classmethod
    def registrar(cls, usuario, accion, descripcion):
        autenticado = getattr(usuario, "is_authenticated", False)
        cls.objects.create(usuario=usuario if autenticado else None, accion=accion, descripcion=descripcion[:255])
