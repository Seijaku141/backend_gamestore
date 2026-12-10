# GameStore Lite · Tienda de videojuegos (Django)

Versión simplificada, pensada para **explicarse en 5–8 minutos**: una sola app (`tienda`), 4 modelos propios y cada requisito de la evaluación en un lugar fácil de señalar.

## Instalación

```bash
python -m venv venv && source venv/bin/activate     # Windows: venv\Scripts\activate
pip install -r requirements.txt
python manage.py makemigrations tienda
python manage.py migrate
python manage.py seed          # usuarios de prueba, 12 juegos y 18 pedidos de ejemplo
python manage.py runserver     # http://127.0.0.1:8000/
```

## Usuarios de prueba

| Rol | Usuario | Contraseña | Qué puede hacer |
|---|---|---|---|
| Administrador | `admin` | `admin12345` | Todo: eliminar juegos, ver todo el historial, asignar roles en `/admin/` |
| Vendedor | `vendedor` | `vendedor12345` | Inventario (crear/editar), pedidos, reporte, su historial |
| Cliente | `cliente` | `cliente12345` | Comprar, ver y cancelar sus pedidos, perfil |

## Guion para la defensa (≈ 6 min)

1. **Idea (30 s):** tienda de videojuegos con diseño minimalista: el cliente compra, el personal gestiona inventario y pedidos.
2. **Modelos (1 min)** – `tienda/models.py`: `Plataforma` → `Videojuego` → `Pedido` (también apunta al `User`) y `Historial`. Un juego pertenece a una plataforma; un pedido es de un cliente y de un juego.
3. **Roles (1 min)** – `tienda/roles.py`: tres grupos de Django y el decorador `rol_requerido`. Demo: entrar como cliente a `/panel/` → error 403.
4. **Compra y reglas de negocio (1,5 min)** – `views.comprar` y `Pedido.cambiar_estado`:
   - no se vende más que el stock;
   - el pedido solo sigue el flujo *pendiente → pagado → enviado → entregado* (o cancelado);
   - cancelar devuelve el stock; no se puede borrar un juego que tiene pedidos.
5. **Panel y reporte (1 min):** dashboard con 4 indicadores y un gráfico; reporte filtrable por fecha/estado exportable a CSV; historial de acciones.
6. **API (1 min):** en Postman, `GET /api/videojuegos/` y `POST /api/videojuegos/` (con usuario `vendedor`); el juego aparece en la web.
7. **Despliegue y cierre (30 s):** URL publicada en PythonAnywhere.

## Dónde está cada requisito

| Req. | Dónde |
|---|---|
| RF01 Django | `config/` + app `tienda/` (modelos, vistas, formularios, urls, plantillas) |
| RF02 Modelos | `tienda/models.py` (4 modelos con FK) |
| RF03 CRUD | Videojuegos en `/inventario/` (crear, ver, editar, eliminar con confirmación y mensajes) |
| RF04 Validaciones | `tienda/forms.py` (duplicados, correo único, rangos) y reglas de negocio arriba |
| RF05 Sesiones | `/ingresar/`, `/salir/`, `/registro/`; `login_required` redirige al login |
| RF06 Roles | `tienda/roles.py`; se asignan desde `/admin/` → Usuarios → Grupos |
| RF07 Perfil | `/perfil/` (editar datos, ver rol) y `/perfil/clave/` |
| RF08 Dashboard | `/panel/` (4 indicadores, gráfico Chart.js, recientes) |
| RF09 Búsqueda/filtros | Catálogo e inventario: búsqueda + plataforma + stock + orden + paginación |
| RF10 Estados | `Pedido.FLUJO`; botones en `/pedidos/` |
| RF11 Reporte | `/reporte/` con filtros + CSV |
| RF12 Historial | `/historial/` (usuario, acción, fecha/hora) |
| RF13 API | `tienda/api.py` → `/api/videojuegos/` (GET, POST) |
| RF14 Hosting | Sección siguiente |
| RF15 Adicional | Correo automático de confirmación al comprar (`views.comprar`; en desarrollo sale por consola) |

## API

| Método | URL | Acceso |
|---|---|---|
| GET | `/api/videojuegos/` (paginado) y `/api/videojuegos/<id>/` | Público |
| POST | `/api/videojuegos/` | Administrador y Vendedor (Basic Auth) |
| GET | `/api/plataformas/` (para conocer los ids) | Público |

```json
{"nombre": "Celeste", "plataforma": 4, "precio": 12990, "stock": 10, "descripcion": "Escala la montaña.", "activo": true}
```

## Despliegue en PythonAnywhere (gratis)

1. En una consola Bash: `git clone <tu-repo> gamestore && cd gamestore`, `python3.12 -m venv ~/venv && source ~/venv/bin/activate`, `pip install -r requirements.txt`, luego `makemigrations tienda`, `migrate`, `seed` y `collectstatic --noinput`.
2. *Web → Add a new web app → Manual configuration*. Virtualenv: `/home/<usuario>/venv`.
3. En el archivo WSGI:
   ```python
   import os, sys
   sys.path.insert(0, "/home/<usuario>/gamestore")
   os.environ["DJANGO_SETTINGS_MODULE"] = "config.settings"
   os.environ["DJANGO_DEBUG"] = "0"
   os.environ["DJANGO_SECRET_KEY"] = "<clave-larga-aleatoria>"
   os.environ["DJANGO_ALLOWED_HOSTS"] = "<usuario>.pythonanywhere.com"
   os.environ["DJANGO_CSRF_ORIGINS"] = "https://<usuario>.pythonanywhere.com"
   from django.core.wsgi import get_wsgi_application
   application = get_wsgi_application()
   ```
4. *Static files*: `/static/` → `/home/<usuario>/gamestore/staticfiles`. Pulsa **Reload**.

## Declaración de uso de IA

> Completa antes de entregar: *“Usé Claude (Anthropic) como apoyo para generar la estructura inicial del código. Revisé y probé el resultado y lo adapté así: …”*
