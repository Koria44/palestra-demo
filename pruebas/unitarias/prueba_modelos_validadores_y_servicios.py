"""
Pruebas unitarias exhaustivas de modelos, validadores (RUT chileno Modulo 11,
puntajes en escala 1.0 a 7.0, cupos y horarios), servicios de reportes,
sanitizacion contra inyeccion de formulas CSV y comandos de gestion (Seccion 10.1).
"""
from datetime import time
from decimal import Decimal
from pathlib import Path
import pytest
from django.core.exceptions import ValidationError
from django.core.management import call_command
from django.core.management.base import CommandError
from django.utils import timezone
from apps.cuentas.models import Usuario
from apps.cuentas.validadores import (
    validar_correo_electronico,
    validar_rut_chileno,
    validar_solo_letras,
    validar_telefono_chileno,
)
from apps.deportes.models import Disciplina, PerfilEntrenador, PerfilEstudiante
from apps.reportes.servicios import (
    calcular_tendencia_evaluaciones,
    sanitizar_celda_csv,
)
from apps.seguimiento.models import Evaluacion, SesionEntrenamiento


class PruebasUnitariasValidadoresYServicios:
    """Pruebas unitarias de funciones de validacion, calculo y sanitizacion CSV."""

    @pytest.mark.parametrize(
        "rut_entrada,rut_esperado",
        [
            ("14.567.890-0", "14567890-0"),
            ("16234567-2", "16234567-2"),
            ("21.456.789-k", "21456789-K"),
            ("181234563", "18123456-3"),
        ],
    )
    def test_validar_rut_chileno_casos_validos(
        self, rut_entrada: str, rut_esperado: str
    ) -> None:
        assert validar_rut_chileno(rut_entrada) == rut_esperado

    @pytest.mark.parametrize(
        "rut_invalido",
        [
            "",
            "123-4",
            "00.500.123-4",
            "14.567.890-9",
            "21.456.789-0",
        ],
    )
    def test_validar_rut_chileno_casos_invalidos(self, rut_invalido: str) -> None:
        with pytest.raises(ValidationError):
            validar_rut_chileno(rut_invalido)

    @pytest.mark.parametrize(
        "valor_peligroso,esperado",
        [
            ("=cmd|' /C calc'!A0", "'=cmd|' /C calc'!A0"),
            ("+SUM(A1:A10)", "'+SUM(A1:A10)"),
            ("-2+3+cmd", "'-2+3+cmd"),
            ("@SUM(1+1)", "'@SUM(1+1)"),
            ("  =HYPERLINK()", "'  =HYPERLINK()"),
            ("Texto seguro normal", "Texto seguro normal"),
        ],
    )
    def test_sanitizacion_inyeccion_formulas_csv(
        self, valor_peligroso: str, esperado: str
    ) -> None:
        assert sanitizar_celda_csv(valor_peligroso) == esperado

    def test_calculo_tendencia_evaluaciones(self) -> None:
        assert calcular_tendencia_evaluaciones([]) == "Sin evaluaciones"
        assert calcular_tendencia_evaluaciones([5.5]) == "Estable"
        assert calcular_tendencia_evaluaciones([4.5, 4.8, 6.0, 6.5]) == "En alza"
        assert calcular_tendencia_evaluaciones([6.5, 6.2, 4.5, 4.0]) == "En baja"
        assert calcular_tendencia_evaluaciones([5.5, 5.6, 5.5, 5.6]) == "Estable"

    @pytest.mark.parametrize(
        "telefono_valido,normalizado",
        [
            ("+56987654321", "+56987654321"),
            ("987654321", "+56987654321"),
            ("56987654321", "+56987654321"),
            ("+56 9 8765 4321", "+56987654321"),
            ("+56223456789", "+56223456789"),
        ],
    )
    def test_validar_telefono_chileno_casos_validos(
        self, telefono_valido: str, normalizado: str
    ) -> None:
        assert validar_telefono_chileno(telefono_valido) == normalizado

    @pytest.mark.parametrize(
        "telefono_invalido",
        [
            "",
            "   ",
            "+5698765432a",
            "telefono123",
            "12345",
            "+12345678901",
            "+56012345678",
        ],
    )
    def test_validar_telefono_chileno_casos_invalidos(
        self, telefono_invalido: str
    ) -> None:
        with pytest.raises(ValidationError):
            validar_telefono_chileno(telefono_invalido)

    @pytest.mark.parametrize(
        "texto_invalido",
        [
            "Daniel123",
            "Vicente 2",
            "Carlos@Roman",
            "A",
        ],
    )
    def test_validar_solo_letras_rechaza_numeros_y_simbolos(
        self, texto_invalido: str
    ) -> None:
        with pytest.raises(ValidationError):
            validar_solo_letras(texto_invalido, "Los nombres")

    def test_validar_solo_letras_acepta_tildes_y_enes(self) -> None:
        assert validar_solo_letras("  Carlos   Román ", "Los nombres") == "Carlos Román"
        assert validar_solo_letras("María José O'Higgins", "Los nombres") == "María José O'Higgins"

    @pytest.mark.parametrize(
        "correo_invalido",
        [
            "",
            "sin_arroba.cl",
            "usuario@dominio",
            "usuario@dominio.c",
            "espacio usuario@palestra.cl",
        ],
    )
    def test_validar_correo_electronico_rechaza_invalidos(
        self, correo_invalido: str
    ) -> None:
        with pytest.raises(ValidationError):
            validar_correo_electronico(correo_invalido)

    def test_validar_correo_electronico_valido(self) -> None:
        assert (
            validar_correo_electronico("  Daniel.Pardo@Palestra.CL ")
            == "daniel.pardo@palestra.cl"
        )


@pytest.mark.django_db
class PruebasUnitariasModelosYRestricciones:
    """Pruebas unitarias de reglas de negocio en modelos Disciplina, Sesion y Evaluacion."""

    def test_validacion_cupo_y_horario_en_disciplina(self) -> None:
        disc_cupo_cero = Disciplina(
            nombre="Disciplina Invalida Cupo",
            descripcion="Prueba",
            cupo_maximo=0,
            dia=Disciplina.DIA_LUNES,
            hora_inicio=time(10, 0),
            hora_termino=time(12, 0),
            lugar="Cancha",
        )
        with pytest.raises(ValidationError):
            disc_cupo_cero.clean()

        disc_horario_invertido = Disciplina(
            nombre="Disciplina Horario Invertido",
            descripcion="Prueba",
            cupo_maximo=15,
            dia=Disciplina.DIA_LUNES,
            hora_inicio=time(18, 0),
            hora_termino=time(16, 0),
            lugar="Cancha",
        )
        with pytest.raises(ValidationError):
            disc_horario_invertido.clean()

    def test_validacion_escala_chilena_en_evaluacion(self) -> None:
        u_ent = Usuario.objects.create_user(
            username="ent_u", email="ent_u@palestra.cl", rol=Usuario.ROL_ENTRENADOR
        )
        ent = PerfilEntrenador.objects.create(
            usuario=u_ent,
            rut="14.567.890-0",
            nombres="Juan",
            apellidos="Pérez",
            especialidad="Fútbol",
        )
        u_est = Usuario.objects.create_user(
            username="est_u", email="est_u@palestra.cl", rol=Usuario.ROL_ESTUDIANTE
        )
        est = PerfilEstudiante.objects.create(
            usuario=u_est,
            rut="18.123.456-3",
            nombres="Diego",
            apellidos="Rojas",
            curso_o_carrera="Ingeniería",
        )
        disc = Disciplina.objects.create(
            nombre="Fútbol Sala",
            descripcion="Test",
            cupo_maximo=12,
            dia=Disciplina.DIA_JUEVES,
            hora_inicio=time(14, 0),
            hora_termino=time(16, 0),
            lugar="Gimnasio",
        )
        sesion = SesionEntrenamiento.objects.create(
            disciplina=disc, fecha=timezone.localdate(), entrenador=ent
        )

        # Nota menor a 1.0 falla
        eval_baja = Evaluacion(
            sesion=sesion,
            estudiante=est,
            puntaje=Decimal("0.5"),
            registrado_por=u_ent,
        )
        with pytest.raises(ValidationError):
            eval_baja.clean()

        # Nota mayor a 7.0 falla
        eval_alta = Evaluacion(
            sesion=sesion,
            estudiante=est,
            puntaje=Decimal("7.5"),
            registrado_por=u_ent,
        )
        with pytest.raises(ValidationError):
            eval_alta.clean()

        # Nota 6.5 es valida
        eval_ok = Evaluacion(
            sesion=sesion,
            estudiante=est,
            puntaje=Decimal("6.5"),
            registrado_por=u_ent,
        )
        eval_ok.clean()
        eval_ok.save()
        assert eval_ok.pk is not None

    def test_comandos_gestion_generar_claves_respaldo_y_bloqueo_seed_produccion(
        self, tmp_path: Path, settings
    ) -> None:
        # 1. generar_claves se ejecuta sin error
        call_command("generar_claves")

        # 2. exportar_respaldo cifra y luego descifra verificando integridad
        archivo_enc = tmp_path / "respaldo_test.json.enc"
        call_command("exportar_respaldo", salida=str(archivo_enc))
        assert archivo_enc.exists()
        contenido = archivo_enc.read_text(encoding="utf-8")
        assert contenido.startswith("enc1:")
        call_command("exportar_respaldo", descifrar=str(archivo_enc))

        # 3. cargar_datos_demo se niega a ejecutarse si DEBUG=False (Seccion 12)
        settings.DEBUG = False
        with pytest.raises(CommandError):
            call_command("cargar_datos_demo")
