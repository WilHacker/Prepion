import uuid
from datetime import UTC, date, datetime, timedelta

import pytest

from app.features.ranking.domain.puntaje import (
    RespuestaRanking,
    calcular_estadisticas,
    etiqueta_publica,
    limpiar_alias,
)
from app.shared.domain.errores import ReglaDeNegocioError

HOY = date(2026, 11, 30)
AHORA = datetime(2026, 11, 30, 15, 0, tzinfo=UTC)
ANA = uuid.UUID(int=1)
BETO = uuid.UUID(int=2)


def _r(usuario: uuid.UUID, pregunta: int, ok: bool = True, ms: int = 3000, dias_atras: int = 0):
    return RespuestaRanking(
        usuario, uuid.UUID(int=1000 + pregunta), ok, ms, AHORA - timedelta(days=dias_atras)
    )


def _de(estadisticas, usuario):
    return next(e for e in estadisticas if e.usuario_id == usuario)


def test_las_respuestas_de_menos_de_un_segundo_no_cuentan():
    estadisticas = calcular_estadisticas([_r(ANA, 1, ms=999), _r(ANA, 2, ms=1000)], HOY)

    assert _de(estadisticas, ANA).total_respondidas == 1


def test_quien_solo_responde_muy_rapido_ni_aparece():
    assert calcular_estadisticas([_r(ANA, 1, ms=200), _r(ANA, 2, ms=300)], HOY) == []


def test_repetir_la_misma_pregunta_el_mismo_dia_no_infla_el_puntaje():
    repetidas = [_r(ANA, 1) for _ in range(50)]

    estadistica = _de(calcular_estadisticas(repetidas, HOY), ANA)

    assert estadistica.total_respondidas == 1
    assert estadistica.puntaje == 1


def test_la_misma_pregunta_otro_dia_si_cuenta_como_repaso():
    estadisticas = calcular_estadisticas([_r(ANA, 1), _r(ANA, 1, dias_atras=1)], HOY)

    assert _de(estadisticas, ANA).total_respondidas == 2


def test_la_primera_respuesta_del_dia_es_la_que_vale():
    primera = _r(ANA, 1, ok=False)
    segunda = RespuestaRanking(ANA, primera.pregunta_id, True, 3000, AHORA + timedelta(hours=1))

    assert _de(calcular_estadisticas([segunda, primera], HOY), ANA).precision_porcentaje == 0


def test_adivinar_al_azar_no_le_gana_a_estudiar_con_constancia():
    # Beto contesta mucho al azar (20 % de aciertos); Ana responde menos pero bien y a diario.
    beto = [_r(BETO, i, ok=i % 5 == 0) for i in range(200)]
    ana = [_r(ANA, i, dias_atras=i % 5) for i in range(60)]

    estadisticas = calcular_estadisticas(beto + ana, HOY)

    assert estadisticas[0].usuario_id == ANA
    assert _de(estadisticas, BETO).puntaje < _de(estadisticas, ANA).puntaje


def test_la_constancia_suma_hasta_el_doble():
    un_dia = [_r(ANA, i) for i in range(30)]
    treinta_dias = [_r(BETO, i, dias_atras=i) for i in range(30)]

    estadisticas = calcular_estadisticas(un_dia + treinta_dias, HOY)

    assert _de(estadisticas, ANA).puntaje == 30 + 1  # 30 × 1.0 × (1 + 1/30)
    assert _de(estadisticas, BETO).puntaje == 60  # 30 × 1.0 × 2


@pytest.mark.parametrize(
    ("dias_atras", "racha"),
    [([0], 1), ([0, 1, 2], 3), ([1, 2], 2), ([0, 2, 3], 1), ([2, 3], 0)],
)
def test_la_racha_cuenta_dias_seguidos_hasta_hoy_o_ayer(dias_atras: list[int], racha: int):
    respuestas = [_r(ANA, i, dias_atras=d) for i, d in enumerate(dias_atras)]

    assert _de(calcular_estadisticas(respuestas, HOY), ANA).racha_dias == racha


def test_el_empate_se_resuelve_siempre_igual():
    iguales = [_r(ANA, 1), _r(BETO, 1)]

    assert calcular_estadisticas(iguales, HOY) == calcular_estadisticas(iguales[::-1], HOY)


def test_las_fechas_sin_zona_se_toman_como_utc():
    ingenua = RespuestaRanking(ANA, uuid.UUID(int=9), True, 3000, datetime(2026, 11, 30, 10, 0))

    assert _de(calcular_estadisticas([ingenua], HOY), ANA).racha_dias == 1


def test_la_etiqueta_publica_no_revela_el_uuid_y_es_estable():
    etiqueta = etiqueta_publica(ANA, None)

    assert etiqueta.startswith("Postulante #")
    assert len(etiqueta) == len("Postulante #0000")
    assert str(ANA) not in etiqueta
    assert etiqueta == etiqueta_publica(ANA, None)
    assert etiqueta_publica(ANA, "Willi") == "Willi"


@pytest.mark.parametrize(
    ("texto", "esperado"),
    [("  Ana   María ", "Ana María"), ("willi_99", "willi_99"), ("Ñandú.Fuerte", "Ñandú.Fuerte")],
)
def test_limpia_el_alias(texto: str, esperado: str):
    assert limpiar_alias(texto) == esperado


@pytest.mark.parametrize(
    "texto",
    ["ab", "a" * 25, "<script>", "Ana@correo.com", "ana\u202eevil", "Postulante #0001", "😀😀😀"],
)
def test_rechaza_alias_peligrosos_o_que_suplantan(texto: str):
    with pytest.raises(ReglaDeNegocioError):
        limpiar_alias(texto)
