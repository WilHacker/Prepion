import 'dart:convert';

import 'package:drift/drift.dart';
import 'package:drift/native.dart';
import 'package:flutter_test/flutter_test.dart';
import 'package:prepion/features/simulacro/data/simulacro_repositorio.dart';
import 'package:prepion/features/simulacro/domain/simulacro.dart';
import 'package:prepion/shared/database/app_database.dart';

void main() {
  late AppDatabase db;
  late SimulacroRepositorio repo;

  setUp(() async {
    db = AppDatabase(NativeDatabase.memory());
    repo = SimulacroRepositorio(db);
    await db
        .into(db.examenes)
        .insert(
          ExamenesCompanion.insert(
            id: 'e1',
            gestion: '2-2026',
            tipo: '1op',
            archivo: 'x',
          ),
        );
    for (final (id, materia) in [
      ('t1', 'Aritmética-Álgebra'),
      ('t2', 'Geometría-Trigonometría'),
      ('t3', 'Física'),
      ('t4', 'Historia'),
    ]) {
      await db
          .into(db.temas)
          .insert(
            TemasCompanion.insert(id: id, materia: materia, nombre: 'Tema $id'),
          );
    }
    Future<void> pregunta(String id, String? tema) => db
        .into(db.preguntas)
        .insert(
          PreguntasCompanion.insert(
            id: id,
            examenId: 'e1',
            codigo: id,
            temaId: Value(tema),
            enunciado: 'Enunciado $id',
            opciones: const ['a', 'b'],
            respuesta: 'A',
            explicacion: 'Porque',
            fuente: 'F',
          ),
        );
    await pregunta('p1', 't1');
    await pregunta('p2', 't2');
    await pregunta('p3', 't3');
    await pregunta('p4', 't4'); // materia que no es oficial
    await pregunta('p5', null); // sin tema
  });

  tearDown(() => db.close());

  ResultadoSimulacro resultado({int correctas = 6, int total = 10}) =>
      ResultadoSimulacro(
        correctas: correctas,
        total: total,
        puntaje: (100 * correctas / total).round(),
        aprobado: 100 * correctas / total >= 51,
        porMateria: [
          ResultadoMateria(
            materia: 'Física',
            correctas: correctas,
            total: total,
          ),
        ],
      );

  Future<void> guardar(String id, DateTime fin, {int correctas = 6}) =>
      repo.guardar(
        idSimulacro: id,
        modo: ModoSimulacro.rapido,
        resultado: resultado(correctas: correctas),
        tiempo: const Duration(minutes: 30),
        entregaAutomatica: false,
        finalizadoEn: fin,
      );

  test('el banco trae solo preguntas de materias oficiales y junta las matemáticas', () async {
    final banco = await repo.bancoCompleto();

    expect(
      {for (final p in banco) p.pregunta.id: p.materia},
      {'p1': 'Matemáticas', 'p2': 'Matemáticas', 'p3': 'Física'},
    );
  });

  test('guarda el simulacro con su nota, tiempo y desglose', () async {
    await guardar('s1', DateTime.utc(2026, 12, 1, 15));

    final [s] = await repo.historial();

    expect(s.idSimulacro, 's1');
    expect(s.modo, 'rapido');
    expect(s.puntaje, 60);
    expect(s.aprobado, isTrue);
    expect(s.tiempoMs, 30 * 60 * 1000);
    expect(s.limiteMs, 45 * 60 * 1000);
    expect(s.sincronizado, isFalse);
    expect(jsonDecode(s.porMateria), [
      {'materia': 'Física', 'correctas': 6, 'total': 10},
    ]);
  });

  test(
    'el historial va del más nuevo al más viejo y respeta el límite',
    () async {
      await guardar('viejo', DateTime.utc(2026, 11, 28));
      await guardar('nuevo', DateTime.utc(2026, 12, 1));
      await guardar('medio', DateTime.utc(2026, 11, 30));

      expect(
        [for (final s in await repo.historial()) s.idSimulacro],
        ['nuevo', 'medio', 'viejo'],
      );
      expect(await repo.historial(limite: 1), hasLength(1));
    },
  );

  test('guardar dos veces el mismo simulacro no lo duplica', () async {
    await guardar('s1', DateTime.utc(2026, 12, 1), correctas: 3);
    await guardar('s1', DateTime.utc(2026, 12, 1), correctas: 8);

    final historial = await repo.historial();
    expect(historial, hasLength(1));
    expect(historial.single.correctas, 8);
  });

  test(
    'lleva la cuenta de lo pendiente de enviar y lo marca al sincronizar',
    () async {
      await guardar('a', DateTime.utc(2026, 11, 29));
      await guardar('b', DateTime.utc(2026, 11, 30));

      expect(
        [for (final s in await repo.pendientesDeSincronizar()) s.idSimulacro],
        ['a', 'b'],
      );
      await repo.marcarSincronizado('a');

      expect(
        [for (final s in await repo.pendientesDeSincronizar()) s.idSimulacro],
        ['b'],
      );
    },
  );

  test(
    'el cuerpo para la API trae la hora en UTC y el desglose como lista',
    () async {
      await guardar('s1', DateTime.utc(2026, 12, 1, 15));
      final [s] = await repo.historial();

      final cuerpo = cuerpoDeSimulacro(s);

      expect(cuerpo['idSimulacro'], 's1');
      expect(cuerpo['modo'], 'rapido');
      expect(cuerpo['totalPreguntas'], 10);
      expect(cuerpo['correctas'], 6);
      expect(cuerpo['tiempoMs'], 1800000);
      expect(cuerpo['limiteMs'], 2700000);
      expect(cuerpo['entregaAutomatica'], false);
      expect(cuerpo['finalizadoEn'], '2026-12-01T15:00:00.000Z');
      expect(cuerpo['porMateria'], [
        {'materia': 'Física', 'correctas': 6, 'total': 10},
      ]);
      expect(
        cuerpo.containsKey('puntaje'),
        isFalse,
      ); // la nota la calcula el servidor
    },
  );
}
