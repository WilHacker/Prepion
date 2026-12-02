import 'package:flutter_riverpod/flutter_riverpod.dart';
import 'package:flutter_riverpod/misc.dart' show Override;
import 'package:flutter_test/flutter_test.dart';
import 'package:material_ui/material_ui.dart';
import 'package:prepion/app/theme.dart';
import 'package:prepion/features/practica/data/imagenes_cache_service.dart';
import 'package:prepion/features/practica/presentation/widgets/tarjeta_pregunta.dart';
import 'package:prepion/shared/database/app_database.dart';

Pregunta _pregunta({String? rutaImagen}) => Pregunta(
  id: 'p1',
  examenId: 'e1',
  codigo: 'S2-B19',
  temaId: null,
  enunciado: '¿Qué mantiene el equilibrio interno?',
  opciones: const ['Metabolismo', 'Homeostasis', 'Herencia'],
  respuesta: 'B',
  explicacion: 'La homeostasis.',
  rutaImagen: rutaImagen,
  fuente: 'Fuente de prueba',
  verificada: false,
);

Widget _envolver(Widget hijo, {List<Override> overrides = const []}) =>
    ProviderScope(
      overrides: overrides,
      child: MaterialApp(
        home: Scaffold(body: SingleChildScrollView(child: hijo)),
      ),
    );

OutlinedButton _boton(WidgetTester tester, String texto) =>
    tester.widget<OutlinedButton>(find.widgetWithText(OutlinedButton, texto));

void main() {
  testWidgets('avisa la letra elegida cuando se toca una opción', (
    tester,
  ) async {
    // Preparar
    String? elegida;
    await tester.pumpWidget(
      _envolver(
        TarjetaPregunta(
          pregunta: _pregunta(),
          onElegir: (letra) => elegida = letra,
          onNoSe: () {},
        ),
      ),
    );

    // Actuar
    await tester.tap(find.text('B) Homeostasis'));

    // Verificar
    expect(elegida, 'B');
  });

  testWidgets('avisa cuando se toca "No sé"', (tester) async {
    // Preparar
    var noSe = false;
    await tester.pumpWidget(
      _envolver(
        TarjetaPregunta(
          pregunta: _pregunta(),
          onElegir: (_) {},
          onNoSe: () => noSe = true,
        ),
      ),
    );

    // Actuar
    await tester.tap(find.text('No sé'));

    // Verificar
    expect(noSe, isTrue);
  });

  testWidgets('bloquea los botones cuando ya se muestra la clave', (
    tester,
  ) async {
    // Actuar
    await tester.pumpWidget(
      _envolver(
        TarjetaPregunta(
          pregunta: _pregunta(),
          onElegir: (_) {},
          onNoSe: () {},
          letraElegida: 'C',
          muestraClave: true,
        ),
      ),
    );

    // Verificar
    expect(_boton(tester, 'A) Metabolismo').onPressed, isNull);
    expect(_boton(tester, 'B) Homeostasis').onPressed, isNull);
    expect(
      tester
          .widget<TextButton>(find.widgetWithText(TextButton, 'No sé'))
          .onPressed,
      isNull,
    );
  });

  testWidgets('pinta la correcta en azul y la elegida equivocada en naranja', (
    tester,
  ) async {
    // Actuar
    await tester.pumpWidget(
      _envolver(
        TarjetaPregunta(
          pregunta: _pregunta(),
          onElegir: (_) {},
          onNoSe: () {},
          letraElegida: 'C',
          muestraClave: true,
        ),
      ),
    );

    // Verificar
    Color? fondo(String texto) => _boton(
      tester,
      texto,
    ).style?.backgroundColor?.resolve({WidgetState.disabled});
    expect(fondo('B) Homeostasis'), ColoresPrepion.tinteCorrecto);
    expect(fondo('C) Herencia'), ColoresPrepion.tinteIncorrecto);
    expect(fondo('A) Metabolismo'), TokensPrepion.oscuro.superficie);
  });

  testWidgets('muestra solo las letras cuando la pregunta es una imagen', (
    tester,
  ) async {
    // Actuar
    await tester.pumpWidget(
      _envolver(
        TarjetaPregunta(
          pregunta: _pregunta(
            rutaImagen: 'assets/imagenes/2026-2-2op_S1-A1.png',
          ),
          onElegir: (_) {},
          onNoSe: () {},
        ),
      ),
    );

    // Verificar
    expect(find.text('B) Homeostasis'), findsNothing);
    expect(find.widgetWithText(OutlinedButton, 'B'), findsOneWidget);
  });

  testWidgets('muestra el texto de las opciones si la imagen aún no se bajó', (
    tester,
  ) async {
    // Preparar: una imagen de la API que no está ni en caché ni en el APK.
    await tester.pumpWidget(
      _envolver(
        TarjetaPregunta(
          pregunta: _pregunta(rutaImagen: 'examen_A1_ab12cd34.png'),
          onElegir: (_) {},
          onNoSe: () {},
        ),
        overrides: [
          imagenDePreguntaProvider('examen_A1_ab12cd34.png')
              .overrideWith((ref) => null),
        ],
      ),
    );
    await tester.pumpAndSettle();

    // Verificar: sin imagen, la pregunta se puede responder con su texto.
    expect(find.text('B) Homeostasis'), findsOneWidget);
  });

  testWidgets(
    'en modo examen resalta lo elegido sin revelar la respuesta correcta',
    (tester) async {
      await tester.pumpWidget(
        _envolver(
          TarjetaPregunta(
            pregunta: _pregunta(),
            modoExamen: true,
            letraElegida: 'C',
            onElegir: (_) {},
            onNoSe: () {},
          ),
        ),
      );

      expect(find.byIcon(Icons.radio_button_checked_rounded), findsOneWidget);
      expect(find.byIcon(Icons.check_circle_rounded), findsNothing);
      expect(find.byIcon(Icons.cancel_rounded), findsNothing);
      expect(find.text('Dejar en blanco'), findsOneWidget);
      expect(find.text('No sé'), findsNothing);
    },
  );
}
