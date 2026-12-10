from django import forms
from django.contrib.auth.forms import AuthenticationForm, PasswordChangeForm, UserCreationForm
from django.contrib.auth.models import User

from .models import Historial, Pedido, Plataforma, Videojuego


class Estilo:
    """Aplica clases de Bootstrap a todos los campos."""

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        for campo in self.fields.values():
            if isinstance(campo.widget, forms.CheckboxInput):
                clase = "form-check-input"
            elif isinstance(campo.widget, forms.Select):
                clase = "form-select"
            else:
                clase = "form-control"
            campo.widget.attrs["class"] = clase


class LoginForm(Estilo, AuthenticationForm):
    pass


class ClaveForm(Estilo, PasswordChangeForm):
    pass


class RegistroForm(Estilo, UserCreationForm):
    first_name = forms.CharField(label="Nombre", max_length=60)
    last_name = forms.CharField(label="Apellido", max_length=60)
    email = forms.EmailField(label="Correo electrónico")

    class Meta(UserCreationForm.Meta):
        model = User
        fields = ("username", "first_name", "last_name", "email")

    def clean_email(self):
        email = self.cleaned_data["email"].lower()
        if User.objects.filter(email__iexact=email).exists():
            raise forms.ValidationError("Ya existe una cuenta con este correo.")
        return email


class PerfilForm(Estilo, forms.ModelForm):
    class Meta:
        model = User
        fields = ("first_name", "last_name", "email")
        labels = {"first_name": "Nombre", "last_name": "Apellido", "email": "Correo electrónico"}

    def clean_email(self):
        email = self.cleaned_data["email"].lower()
        if User.objects.filter(email__iexact=email).exclude(pk=self.instance.pk).exists():
            raise forms.ValidationError("Ese correo ya lo usa otra cuenta.")
        return email


class VideojuegoForm(Estilo, forms.ModelForm):
    class Meta:
        model = Videojuego
        fields = ["nombre", "plataforma", "precio", "stock", "descripcion", "activo"]
        widgets = {"descripcion": forms.Textarea(attrs={"rows": 3})}

    def clean(self):
        datos = super().clean()
        nombre, plataforma = (datos.get("nombre") or "").strip(), datos.get("plataforma")
        if nombre and plataforma:
            repetido = Videojuego.objects.filter(nombre__iexact=nombre, plataforma=plataforma)
            if repetido.exclude(pk=self.instance.pk).exists():
                self.add_error("nombre", f"«{nombre}» ya está registrado para {plataforma}.")
        return datos


class CompraForm(Estilo, forms.Form):
    cantidad = forms.IntegerField(min_value=1, max_value=20, initial=1)


class PagoForm(Estilo, forms.Form):
    metodo_pago = forms.ChoiceField(label="Método de pago", choices=Pedido.MetodoPago.choices)


class FiltroJuegosForm(Estilo, forms.Form):
    q = forms.CharField(label="Buscar", required=False)
    plataforma = forms.ModelChoiceField(Plataforma.objects.all(), required=False, empty_label="Todas las plataformas")
    stock = forms.ChoiceField(required=False, choices=[("", "Todo el stock"), ("bajo", "Stock bajo"), ("agotado", "Agotados")])
    orden = forms.ChoiceField(
        required=False,
        choices=[("nombre", "Nombre A–Z"), ("precio", "Precio: menor a mayor"), ("-precio", "Precio: mayor a menor")],
    )


class FiltroPedidosForm(Estilo, forms.Form):
    q = forms.CharField(label="Buscar", required=False)
    estado = forms.ChoiceField(required=False, choices=[("", "Todos los estados")] + Pedido.Estado.choices)


class FiltroReporteForm(Estilo, forms.Form):
    desde = forms.DateField(required=False, widget=forms.DateInput(attrs={"type": "date"}))
    hasta = forms.DateField(required=False, widget=forms.DateInput(attrs={"type": "date"}))
    estado = forms.ChoiceField(required=False, choices=[("", "Todos los estados")] + Pedido.Estado.choices)

    def clean(self):
        datos = super().clean()
        if datos.get("desde") and datos.get("hasta") and datos["hasta"] < datos["desde"]:
            raise forms.ValidationError("La fecha «hasta» no puede ser anterior a «desde».")
        return datos


class FiltroHistorialForm(Estilo, forms.Form):
    q = forms.CharField(label="Buscar", required=False)
    accion = forms.ChoiceField(required=False, choices=[("", "Todas las acciones")] + Historial.ACCIONES)
