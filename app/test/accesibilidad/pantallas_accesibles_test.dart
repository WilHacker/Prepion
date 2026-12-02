import 'package:drift/drift.dart' show Value;
import 'package:drift/native.dart';
import 'package:flutter_riverpod/flutter_riverpod.dart';
import 'package:flutter_riverpod/misc.dart' show Override;
import 'package:flutter_test/flutter_test.dart';
import 'package:material_ui/material_ui.dart';
import 'package:prepion/app/router.dart';
import 'package:prepion/app/theme.dart';
import 'package:prepion/features/ranking/domain/ranking.dart';
import 'package:prepion/features/ranking/presentation/providers/ranking_provider.dart';
import 'package:prepion/features/reportes/domain/reporte_enviado.dart';
import 'package:prepion/features/reportes/presentation/providers/mis_reportes_provider.dart';
import 'package:prepion/shared/database/app_database.dart';
import 'package:shared_preferences/shared_preferences.dart';

/// Pantallas principales que el estudiante usa en el piloto.
const _pantallas = <(String, String)>[
  ('Inicio', '/inicio'),
  ('Ajustes', '/ajustes'),
  ('Guía de uso', '/guia'),
  ('Progreso', '/progreso'),
  ('Materias (práctica libre)', '/materias'),
  ('Banco de preguntas', '/banco'),
  ('Práctica diaria', '/practica'),
  ('Práctica libre: temas', '/materias/Física'),
  ('Práctica libre: preguntas', '/practica-libre/t2'),
  ('Simulacro: examen', '/simulacro/examen/rapido'),
  ('Inicio de sesión', '/iniciar-sesion'),
  ('Registro', '/registro'),
  ('Simulacro', '/simulacro'),
  ('Ranking', '/ranking'),
  ('Mis reportes', '/ajustes/reportes'),
];

const _escalaDeTexto = 1.3;

List<Override> _sobrescrituras(AppDatabase db) => [
  appDatabaseProvider.overrideWithValue(db),
  rankingProvider.overrideWith(
    (ref, filtro) async => RankingObtenido(
      ranking: const Ranking(
        periodo: PeriodoRanking.semanal,
        materia: null,
        top: [
          FilaRanking(
            posicion: 1,
            alias: 'Postulante con un alias bastante largo',
            puntaje: 48,
            rachaDias: 3,
            precisionPorcentaje: 90,
            totalRespondidas: 40,
            esYo: false,
          ),
        ],
        miPosicion: null,
        totalParticipantes: 1,
      ),
      actualizadoEn: DateTime(2026, 12, 1),
      desdeCache: true,
    ),
  ),
  misReportesProvider.overrideWith(
    (ref) async => MisReportes(
      reportes: [
        ReporteEnviado(
          id: 'r1',
          preguntaId: 'p1',
          motivo: 'imagen_borrosa',
          estado: EstadoReporte.resuelto,
          nota: 'Se corrigió la figura y la respuesta de la pregunta.',
          creadoEn: DateTime(2026, 11, 30),
        ),
      ],
      actualizadoEn: DateTime(2026, 12, 1),
      desdeCache: false,
    ),
  ),
];

/// Un banco chico con las cuatro materias, para ver las pantallas con contenido.
Future<void> _sembrar(AppDatabase db) async {
  await db
      .into(db.examenes)
      .insert(
        ExamenesCompanion.insert(
          id: 'e1',
          gestion: '2-2026',
          tipo: '1op',
          archivo: 'x.pdf',
        ),
      );
  var n = 0;
  for (final (id, materia) in [
    ('t1', 'Aritmética-Álgebra'),
    ('t2', 'Física'),
    ('t3', 'Química'),
    ('t4', 'Biología'),
  ]) {
    await db
        .into(db.temas)
        .insert(
          TemasCompanion.insert(
            id: id,
            materia: materia,
            nombre: 'Tema de $materia',
          ),
        );
    for (var i = 0; i < 2; i++) {
      n++;
      await db
          .into(db.preguntas)
          .insert(
            PreguntasCompanion.insert(
              id: 'p$n',
              examenId: 'e1',
              codigo: 'Q$n',
              temaId: Value(id),
              enunciado:
                  'Un enunciado de $materia lo bastante largo como para ocupar '
                  'varias líneas cuando la letra del sistema está muy ampliada.',
              opciones: const [
                'Primera opción con un texto algo largo',
                'Segunda opción',
                'Tercera opción',
                'Cuarta opción',
                'Quinta opción',
              ],
              respuesta: 'A',
              explicacion: 'Porque sí.',
              fuente: 'Examen de ingreso FCyT · 1.ª opción · 2-2026 · Q$n',
              verificada: const Value(true),
            ),
          );
    }
  }
}

/// Abre la pantalla, corre la comprobación y cierra todo sin dejar temporizadores
/// (las consultas de drift programan uno al cancelarse) ni la base abierta.
Future<void> _probar(
  WidgetTester tester,
  String ruta,
  ThemeData tema,
  Future<void> Function() comprobar,
) async {
  final db = AppDatabase(NativeDatabase.memory());
  await tester.runAsync(() => _sembrar(db));
  SharedPreferences.setMockInitialValues(<String, Object>{});
  tester.view.physicalSize = const Size(411, 891); // un celular común, en dp
  tester.view.devicePixelRatio = 1;
  tester.platformDispatcher.textScaleFactorTestValue = _escalaDeTexto;
  addTearDown(tester.view.reset);
  addTearDown(tester.platformDispatcher.clearAllTestValues);
  await tester.pumpWidget(
    ProviderScope(
      overrides: _sobrescrituras(db),
      child: MaterialApp.router(
        theme: tema,
        routerConfig: crearRouter(initialLocation: ruta),
      ),
    ),
  );
  await tester.pumpAndSettle();
  await comprobar();
  await tester.pumpWidget(const SizedBox.shrink());
  await tester.pump(const Duration(milliseconds: 10));
  await tester.runAsync(db.close);
}

void main() {
  for (final (nombre, ruta) in _pantallas) {
    for (final (tema, etiquetaTema) in [
      (crearTemaPrepion(), 'oscuro'),
      (crearTemaClaroPrepion(), 'claro'),
    ]) {
      group('$nombre · tema $etiquetaTema', () {
        testWidgets('no se desborda con el texto al 130 %', (tester) async {
          await _probar(
            tester,
            ruta,
            tema,
            () async => expect(tester.takeException(), isNull),
          );
        });

        testWidgets('áreas táctiles de 48 dp y botones con etiqueta', (
          tester,
        ) async {
          final semantica = tester.ensureSemantics();
          await _probar(tester, ruta, tema, () async {
            await expectLater(
              tester,
              meetsGuideline(androidTapTargetGuideline),
            );
            await expectLater(
              tester,
              meetsGuideline(labeledTapTargetGuideline),
            );
          });
          semantica.dispose();
        });

        testWidgets('el texto tiene contraste AA', (tester) async {
          final semantica = tester.ensureSemantics();
          await _probar(tester, ruta, tema, () async {
            await expectLater(tester, meetsGuideline(textContrastGuideline));
          });
          semantica.dispose();
        });
      });
    }
  }
}
