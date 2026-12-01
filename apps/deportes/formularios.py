"""
Formularios del Modulo Coordinador Deportivo (Seccion 4.2):
- FormularioDisciplina: alta y edicion de disciplinas deportivas con validacion de nombre, cupo y horario.
- FormularioEntrenador: alta y edicion de entrenadores con validacion estricta de RUT chileno,
  nombres y apellidos sin numeros, correo valido y telefono chileno obligatorio (solo numeros).
- FormularioEstudiante: alta y edicion de estudiantes con validacion estricta de RUT chileno,
  nombres y apellidos sin numeros, correo valido y telefono chileno obligatorio (solo numeros).
- FormularioInscripcion: inscripcion de estudiante en disciplina validando cupo disponible, estado activo y duplicados.
"""
from typing import Any
from django import forms
from apps.cuentas.campos import calcular_indice_ciego_rut
from apps.cuentas.formularios import CLASES_INPUT_PALESTRA
from apps.cuentas.models import Usuario
from apps.cuentas.validadores import (
    validar_correo_electronico,
    validar_rut_chileno,
    validar_solo_letras,
    validar_telefono_chileno,
)
from .models import Disciplina, Inscripcion, PerfilEntrenador, PerfilEstudiante


CLASES_SELECT_PALESTRA = (
    "form-select w-full rounded border border-palestra-borde bg-white px-3 py-2 "
    "text-palestra-texto focus:border-palestra-primario-500 focus:outline-none"
)


class FormularioDisciplina(forms.ModelForm):
    """Formulario para crear y editar disciplinas deportivas."""

    class Meta:
        model = Disciplina
        fields = [
            "nombre",
            "descripcion",
            "cupo_maximo",
            "dia",
            "hora_inicio",
            "hora_termino",
            "lugar",
            "activo",
        ]
        widgets = {
            "nombre": forms.TextInput(
                attrs={
                    "class": CLASES_INPUT_PALESTRA,
                    "placeholder": "Ej.: Fútbol Varones y Damas",
                    "data-solo-letras": "true",
                    "required": True,
                }
            ),
            "descripcion": forms.Textarea(
                attrs={
                    "class": CLASES_INPUT_PALESTRA,
                    "rows": 3,
                    "placeholder": "Descripción técnica y objetivos de la disciplina",
                    "required": True,
                }
            ),
            "cupo_maximo": forms.NumberInput(
                attrs={
                    "class": CLASES_INPUT_PALESTRA,
                    "min": 1,
                    "max": 200,
                    "required": True,
                }
            ),
            "dia": forms.Select(attrs={"class": CLASES_SELECT_PALESTRA, "required": True}),
            "hora_inicio": forms.TimeInput(
                format="%H:%M",
                attrs={"class": CLASES_INPUT_PALESTRA, "type": "time", "required": True},
            ),
            "hora_termino": forms.TimeInput(
                format="%H:%M",
                attrs={"class": CLASES_INPUT_PALESTRA, "type": "time", "required": True},
            ),
            "lugar": forms.TextInput(
                attrs={
                    "class": CLASES_INPUT_PALESTRA,
                    "placeholder": "Ej.: Gimnasio Polideportivo A",
                    "required": True,
                }
            ),
            "activo": forms.CheckboxInput(attrs={"class": "w-4 h-4"}),
        }

    def clean_nombre(self) -> str:
        return validar_solo_letras(
            self.cleaned_data.get("nombre", ""), "El nombre de la disciplina"
        )

    def clean_lugar(self) -> str:
        lugar = str(self.cleaned_data.get("lugar", "")).strip()
        if len(lugar) < 3:
            raise forms.ValidationError(
                "El lugar o recinto debe tener al menos 3 caracteres."
            )
        return lugar


class FormularioEntrenador(forms.ModelForm):
    """
    Formulario para crear o editar un PerfilEntrenador junto con su cuenta Usuario
    y su asignacion a una o varias disciplinas deportivas.
    """

    MODE_ENLACE = "enlace_activacion"
    MODE_TEMPORAL = "contrasena_temporal"

    OPCIONES_MODO_CUENTA = [
        (
            MODE_ENLACE,
            "Enviar enlace de activación de un solo uso por correo (Recomendado: el Coordinador no conoce la contraseña)",
        ),
        (
            MODE_TEMPORAL,
            "Generar contraseña temporal segura (16 caracteres, se muestra una sola vez y exige cambio en el primer ingreso)",
        ),
    ]

    correo = forms.EmailField(
        label="Correo institucional",
        max_length=254,
        required=True,
        widget=forms.EmailInput(
            attrs={
                "class": CLASES_INPUT_PALESTRA,
                "placeholder": "entrenador@institucion.cl",
                "required": True,
            }
        ),
        error_messages={
            "required": "El correo institucional es obligatorio.",
            "invalid": "Ingrese un correo electrónico válido (ejemplo: nombre@institucion.cl).",
        },
    )
    telefono = forms.CharField(
        label="Teléfono (formato chileno obligatorio)",
        max_length=16,
        required=True,
        widget=forms.TextInput(
            attrs={
                "class": CLASES_INPUT_PALESTRA,
                "placeholder": "+56912345678",
                "inputmode": "tel",
                "pattern": r"^(\+?56)?[2-9]\d{8}$",
                "title": "Ingrese un teléfono chileno válido solo con números (ejemplo: +56912345678)",
                "data-solo-telefono-cl": "true",
                "required": True,
            }
        ),
        error_messages={
            "required": "El número de teléfono chileno es obligatorio.",
        },
    )
    disciplinas_asignadas = forms.ModelMultipleChoiceField(
        label="Disciplinas deportivas asignadas",
        queryset=Disciplina.objects.filter(activo=True),
        required=False,
        widget=forms.CheckboxSelectMultiple(),
    )
    modo_creacion_cuenta = forms.ChoiceField(
        label="Método de habilitación de acceso",
        choices=OPCIONES_MODO_CUENTA,
        initial=MODE_ENLACE,
        required=False,
        widget=forms.RadioSelect(),
    )

    class Meta:
        model = PerfilEntrenador
        fields = ["rut", "nombres", "apellidos", "especialidad", "telefono", "activo"]
        widgets = {
            "rut": forms.TextInput(
                attrs={
                    "class": CLASES_INPUT_PALESTRA,
                    "placeholder": "Ej.: 14.567.890-0",
                    "required": True,
                }
            ),
            "nombres": forms.TextInput(
                attrs={
                    "class": CLASES_INPUT_PALESTRA,
                    "placeholder": "Nombres del entrenador (solo letras)",
                    "data-solo-letras": "true",
                    "required": True,
                }
            ),
            "apellidos": forms.TextInput(
                attrs={
                    "class": CLASES_INPUT_PALESTRA,
                    "placeholder": "Apellidos del entrenador (solo letras)",
                    "data-solo-letras": "true",
                    "required": True,
                }
            ),
            "especialidad": forms.TextInput(
                attrs={
                    "class": CLASES_INPUT_PALESTRA,
                    "placeholder": "Ej.: Atletismo y Acondicionamiento",
                    "data-solo-letras": "true",
                    "required": True,
                }
            ),
            "activo": forms.CheckboxInput(attrs={"class": "w-4 h-4"}),
        }

    def __init__(self, *args: Any, **kwargs: Any) -> None:
        super().__init__(*args, **kwargs)
        if self.instance and not self.instance._state.adding and self.instance.usuario_id:
            self.fields["correo"].initial = self.instance.usuario.email
            self.fields["rut"].initial = self.instance.rut_formateado
            self.fields["disciplinas_asignadas"].initial = self.instance.disciplinas.all()

    def clean_rut(self) -> str:
        rut_limpio = validar_rut_chileno(self.cleaned_data.get("rut", ""))
        indice = calcular_indice_ciego_rut(rut_limpio)
        qs = PerfilEntrenador.objects.filter(rut_indice_ciego=indice)
        if self.instance and not self.instance._state.adding:
            qs = qs.exclude(pk=self.instance.pk)
        if qs.exists():
            raise forms.ValidationError("Ya existe un entrenador registrado con este RUT.")
        return rut_limpio

    def clean_nombres(self) -> str:
        return validar_solo_letras(self.cleaned_data.get("nombres", ""), "Los nombres")

    def clean_apellidos(self) -> str:
        return validar_solo_letras(self.cleaned_data.get("apellidos", ""), "Los apellidos")

    def clean_especialidad(self) -> str:
        return validar_solo_letras(
            self.cleaned_data.get("especialidad", ""), "La especialidad"
        )

    def clean_telefono(self) -> str:
        return validar_telefono_chileno(self.cleaned_data.get("telefono", ""))

    def clean_correo(self) -> str:
        correo = validar_correo_electronico(self.cleaned_data.get("correo", ""))
        qs = Usuario.objects.filter(email__iexact=correo)
        if self.instance and not self.instance._state.adding and self.instance.usuario_id:
            qs = qs.exclude(pk=self.instance.usuario_id)
        if qs.exists():
            raise forms.ValidationError(
                "Ya existe una cuenta de usuario registrada con este correo institucional."
            )
        return correo


class FormularioEstudiante(forms.ModelForm):
    """
    Formulario para crear o editar un PerfilEstudiante junto con su cuenta Usuario,
    cifrando RUT y telefono en reposo y exigiendo validacion estricta en servidor.
    """

    MODE_ENLACE = "enlace_activacion"
    MODE_TEMPORAL = "contrasena_temporal"

    OPCIONES_MODO_CUENTA = FormularioEntrenador.OPCIONES_MODO_CUENTA

    correo = forms.EmailField(
        label="Correo institucional",
        max_length=254,
        required=True,
        widget=forms.EmailInput(
            attrs={
                "class": CLASES_INPUT_PALESTRA,
                "placeholder": "estudiante@institucion.cl",
                "required": True,
            }
        ),
        error_messages={
            "required": "El correo institucional es obligatorio.",
            "invalid": "Ingrese un correo electrónico válido (ejemplo: estudiante@institucion.cl).",
        },
    )
    telefono = forms.CharField(
        label="Teléfono (formato chileno obligatorio)",
        max_length=16,
        required=True,
        widget=forms.TextInput(
            attrs={
                "class": CLASES_INPUT_PALESTRA,
                "placeholder": "+56987654321",
                "inputmode": "tel",
                "pattern": r"^(\+?56)?[2-9]\d{8}$",
                "title": "Ingrese un teléfono chileno válido solo con números (ejemplo: +56987654321)",
                "data-solo-telefono-cl": "true",
                "required": True,
            }
        ),
        error_messages={
            "required": "El número de teléfono chileno es obligatorio.",
        },
    )
    modo_creacion_cuenta = forms.ChoiceField(
        label="Método de habilitación de acceso",
        choices=OPCIONES_MODO_CUENTA,
        initial=MODE_ENLACE,
        required=False,
        widget=forms.RadioSelect(),
    )

    class Meta:
        model = PerfilEstudiante
        fields = [
            "rut",
            "nombres",
            "apellidos",
            "curso_o_carrera",
            "telefono",
            "activo",
        ]
        widgets = {
            "rut": forms.TextInput(
                attrs={
                    "class": CLASES_INPUT_PALESTRA,
                    "placeholder": "Ej.: 18.123.456-3",
                    "required": True,
                }
            ),
            "nombres": forms.TextInput(
                attrs={
                    "class": CLASES_INPUT_PALESTRA,
                    "placeholder": "Nombres del estudiante (solo letras)",
                    "data-solo-letras": "true",
                    "required": True,
                }
            ),
            "apellidos": forms.TextInput(
                attrs={
                    "class": CLASES_INPUT_PALESTRA,
                    "placeholder": "Apellidos del estudiante (solo letras)",
                    "data-solo-letras": "true",
                    "required": True,
                }
            ),
            "curso_o_carrera": forms.TextInput(
                attrs={
                    "class": CLASES_INPUT_PALESTRA,
                    "placeholder": "Ej.: Ingeniería en Informática",
                    "required": True,
                }
            ),
            "activo": forms.CheckboxInput(attrs={"class": "w-4 h-4"}),
        }

    def __init__(self, *args: Any, **kwargs: Any) -> None:
        super().__init__(*args, **kwargs)
        if self.instance and not self.instance._state.adding and self.instance.usuario_id:
            self.fields["correo"].initial = self.instance.usuario.email
            self.fields["rut"].initial = self.instance.rut_formateado

    def clean_rut(self) -> str:
        rut_limpio = validar_rut_chileno(self.cleaned_data.get("rut", ""))
        indice = calcular_indice_ciego_rut(rut_limpio)
        qs = PerfilEstudiante.objects.filter(rut_indice_ciego=indice)
        if self.instance and not self.instance._state.adding:
            qs = qs.exclude(pk=self.instance.pk)
        if qs.exists():
            raise forms.ValidationError("Ya existe un estudiante registrado con este RUT.")
        return rut_limpio

    def clean_nombres(self) -> str:
        return validar_solo_letras(self.cleaned_data.get("nombres", ""), "Los nombres")

    def clean_apellidos(self) -> str:
        return validar_solo_letras(self.cleaned_data.get("apellidos", ""), "Los apellidos")

    def clean_curso_o_carrera(self) -> str:
        valor = str(self.cleaned_data.get("curso_o_carrera", "")).strip()
        if len(valor) < 3:
            raise forms.ValidationError(
                "El curso o carrera debe tener al menos 3 caracteres."
            )
        return valor

    def clean_telefono(self) -> str:
        return validar_telefono_chileno(self.cleaned_data.get("telefono", ""))

    def clean_correo(self) -> str:
        correo = validar_correo_electronico(self.cleaned_data.get("correo", ""))
        qs = Usuario.objects.filter(email__iexact=correo)
        if self.instance and not self.instance._state.adding and self.instance.usuario_id:
            qs = qs.exclude(pk=self.instance.usuario_id)
        if qs.exists():
            raise forms.ValidationError(
                "Ya existe una cuenta de usuario registrada con este correo institucional."
            )
        return correo


class FormularioInscripcion(forms.ModelForm):
    """
    Formulario para inscribir a un estudiante activo en una disciplina activa,
    verificando disponibilidad de cupos y ausencia de inscripcion activa duplicada.
    """

    class Meta:
        model = Inscripcion
        fields = ["estudiante", "disciplina"]
        widgets = {
            "estudiante": forms.Select(attrs={"class": CLASES_SELECT_PALESTRA, "required": True}),
            "disciplina": forms.Select(attrs={"class": CLASES_SELECT_PALESTRA, "required": True}),
        }

    def __init__(self, *args: Any, **kwargs: Any) -> None:
        super().__init__(*args, **kwargs)
        self.fields["estudiante"].queryset = PerfilEstudiante.objects.filter(
            activo=True
        ).order_by("apellidos", "nombres")
        self.fields["disciplina"].queryset = Disciplina.objects.filter(
            activo=True
        ).order_by("nombre")

    def clean(self) -> dict[str, Any]:
        datos = super().clean()
        estudiante: PerfilEstudiante | None = datos.get("estudiante")
        disciplina: Disciplina | None = datos.get("disciplina")

        if estudiante and not estudiante.activo:
            raise forms.ValidationError(
                "No es posible inscribir a un estudiante que se encuentra inactivo."
            )
        if disciplina and not disciplina.activo:
            raise forms.ValidationError(
                "No es posible inscribir en una disciplina que se encuentra inactiva."
            )

        if estudiante and disciplina:
            ya_inscrito = Inscripcion.objects.filter(
                estudiante=estudiante,
                disciplina=disciplina,
                estado=Inscripcion.ESTADO_ACTIVA,
            ).exists()
            if ya_inscrito:
                raise forms.ValidationError(
                    "El estudiante seleccionado ya posee una inscripción activa en esta disciplina."
                )

            if disciplina.cupos_disponibles <= 0:
                raise forms.ValidationError(
                    f"La disciplina «{disciplina.nombre}» ha alcanzado su cupo máximo ({disciplina.cupo_maximo} estudiantes)."
                )
        return datos
