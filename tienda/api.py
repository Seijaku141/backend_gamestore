from rest_framework import mixins, permissions, serializers, viewsets
from rest_framework.routers import DefaultRouter

from .models import Historial, Plataforma, Videojuego
from .roles import es_staff_tienda


class SoloStaffEscribe(permissions.BasePermission):
    """GET público; POST solo Administrador y Vendedor."""

    def has_permission(self, request, view):
        if request.method in permissions.SAFE_METHODS:
            return True
        return request.user.is_authenticated and es_staff_tienda(request.user)


class VideojuegoSerializer(serializers.ModelSerializer):
    plataforma_nombre = serializers.CharField(source="plataforma.nombre", read_only=True)

    class Meta:
        model = Videojuego
        fields = ["id", "nombre", "plataforma", "plataforma_nombre", "precio", "stock", "descripcion", "activo"]


class VideojuegoViewSet(mixins.ListModelMixin, mixins.RetrieveModelMixin, mixins.CreateModelMixin,
                        viewsets.GenericViewSet):
    """GET /api/videojuegos/ · GET /api/videojuegos/<id>/ · POST /api/videojuegos/"""

    queryset = Videojuego.objects.select_related("plataforma").filter(activo=True)
    serializer_class = VideojuegoSerializer
    permission_classes = [SoloStaffEscribe]

    def perform_create(self, serializer):
        juego = serializer.save()
        Historial.registrar(self.request.user, "crear", f"API: videojuego «{juego}» creado")


class PlataformaSerializer(serializers.ModelSerializer):
    class Meta:
        model = Plataforma
        fields = ["id", "nombre"]


class PlataformaViewSet(viewsets.ReadOnlyModelViewSet):
    queryset = Plataforma.objects.all()
    serializer_class = PlataformaSerializer
    pagination_class = None


router = DefaultRouter()
router.register("videojuegos", VideojuegoViewSet, basename="api-videojuego")
router.register("plataformas", PlataformaViewSet, basename="api-plataforma")
