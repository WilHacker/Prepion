import 'dart:math';

import 'package:flutter_test/flutter_test.dart';
import 'package:prepion/features/practica/domain/catalogo.dart';
import 'package:prepion/features/simulacro/domain/simulacro.dart';
import 'package:prepion/shared/database/app_database.dart';

PreguntaSimulacro _p(int n, String materia, {String respuesta = 'A'}) =>
    PreguntaSimulacro(
      materia: materia,
      pregunta: Pregunta(
        id: 'p$n',
        examenId: 'e1',
        codigo: 'Q$n',
        temaId: null,
        enunciado: 'Enunciado $n',
        opciones: const ['a', 'b', 'c'],
        respuesta: respuesta,
        explicacion: 'Porque $n',
        rutaImagen: null,
        fuente: 'Fuente',
        verificada: false,
      ),
    );

List<PreguntaSimulacro> _banco(Map<String, int> porMateria) {
  var n = 0;
  return [
    for (final e in porMateria.entries)
      for (var i = 0; i < e.value; i++) _p(n++, e.key),
  ];
}

Map<String, int> _conteo(List<PreguntaSimulacro> preguntas) {
  final conteo = <String, int>{};
  for (final p in preguntas) {
    conteo.update(p.materia, (n) => n + 1, ifAbsent: () => 1);
  }
  return conteo;
}

void main() {
  group('armarSimulacro', () {
    test('reparte parejo entre las cuatro materias oficiales', () {
      final banco = _banco({for (final m in materiasOficiales) m: 20});

      final examen = armarSimulacro(banco, ModoSimulacro.completo, Random(1));

      expect(examen, hasLength(20));
      expect(_conteo(examen), {for (final m in materiasOficiales) m: 5});
    });

    test('el modo rápido son 10 preguntas y el reparto sobrante va a las primeras materias', () {
      final banco = _banco({for (final m in materiasOficiales) m: 20});

      final examen = armarSimulacro(banco, ModoSimulacro.rapido, Random(1));

      expect(examen, hasLength(10));
      expect(_conteo(examen), {
        'Matemáticas': 3,
        'Física': 3,
        'Química': 2,
        'Biología': 2,
      });
    });

    test('si una materia tiene pocas, completa con las de las demás', () {
      final banco = _banco({
        'Matemáticas': 10,
        'Física': 5,
        'Química': 5,
        'Biología': 1,
      });

      final examen = armarSimulacro(banco, ModoSimulacro.completo, Random(1));

      expect(examen, hasLength(20));
      expect(_conteo(examen)['Biología'], 1);
    });

    test('con menos preguntas que el modo entrega todas las que hay', () {
      final banco = _banco({'Física': 3});

      expect(
        armarSimulacro(banco, ModoSimulacro.completo, Random(1)),
        hasLength(3),
      );
      expect(
        armarSimulacro(const [], ModoSimulacro.completo, Random(1)),
        isEmpty,
      );
    });

    test('queda en orden de materia y sin preguntas repetidas', () {
      final banco = _banco({for (final m in materiasOficiales) m: 20});

      final examen = armarSimulacro(banco, ModoSimulacro.completo, Random(7));

      final posiciones = [
        for (final p in examen) materiasOficiales.indexOf(p.materia),
      ];
      expect(posiciones, [...posiciones]..sort());
      expect({for (final p in examen) p.pregunta.id}, hasLength(20));
    });

    test('ignora las materias que no son oficiales', () {
      final banco = _banco({'Historia': 10, 'Física': 2});

      expect(
        armarSimulacro(banco, ModoSimulacro.completo, Random(1)),
        hasLength(2),
      );
    });

    test(
      'el azar cambia qué preguntas salen y la misma semilla las repite',
      () {
        final banco = _banco({for (final m in materiasOficiales) m: 20});
        List<String> ids(int semilla) => [
          for (final p in armarSimulacro(
            banco,
            ModoSimulacro.completo,
            Random(semilla),
          ))
            p.pregunta.id,
        ];

        expect(ids(1), ids(1));
        expect(ids(1), isNot(ids(2)));
      },
    );
  });

  group('calificarSimulacro', () {
    test('la nota va sobre 100 y se aprueba desde 51', () {
      final preguntas = _banco({'Física': 100});

      ResultadoSimulacro con(int correctas) => calificarSimulacro(preguntas, {
        for (var i = 0; i < correctas; i++) i: 'A',
      });

      expect(con(50).puntaje, 50);
      expect(con(50).aprobado, isFalse);
      expect(con(51).puntaje, 51);
      expect(con(51).aprobado, isTrue);
      expect(con(100).puntaje, 100);
    });

    test('las blancas y las erradas valen lo mismo: cero', () {
      final preguntas = [_p(0, 'Física'), _p(1, 'Física'), _p(2, 'Física')];

      final r = calificarSimulacro(preguntas, {0: 'A', 1: 'B'});

      expect(r.correctas, 1);
      expect(r.puntaje, 33);
      expect(r.aprobado, isFalse);
    });

    test(
      'desglosa por materia en el orden oficial e incluye las que sacó en cero',
      () {
        final preguntas = [
          _p(0, 'Química'),
          _p(1, 'Matemáticas'),
          _p(2, 'Matemáticas'),
          _p(3, 'Química'),
        ];

        final r = calificarSimulacro(preguntas, {1: 'A', 2: 'A'});

        expect(
          [for (final m in r.porMateria) (m.materia, m.correctas, m.total)],
          [('Matemáticas', 2, 2), ('Química', 0, 2)],
        );
      },
    );

    test('sin preguntas la nota es 0', () {
      final r = calificarSimulacro(const [], const {});

      expect(r.puntaje, 0);
      expect(r.aprobado, isFalse);
    });
  });

  test('los modos y su tiempo', () {
    expect(ModoSimulacro.completo.preguntas, 20);
    expect(ModoSimulacro.completo.duracion, const Duration(minutes: 90));
    expect(ModoSimulacro.rapido.preguntas, 10);
    expect(ModoSimulacro.rapido.duracion, const Duration(minutes: 45));
    expect(ModoSimulacro.desde('rapido'), ModoSimulacro.rapido);
    expect(ModoSimulacro.desde('otro'), isNull);
    expect(ModoSimulacro.desde(null), isNull);
  });
}
