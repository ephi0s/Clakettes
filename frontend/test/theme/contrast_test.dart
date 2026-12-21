import 'dart:math' as math;

import 'package:flutter_test/flutter_test.dart';
import 'package:material_ui/material_ui.dart';

const _seed = Color(0xFFB8956E);

double _contrast(Color a, Color b) {
  final l1 = a.computeLuminance();
  final l2 = b.computeLuminance();
  final hi = math.max(l1, l2);
  final lo = math.min(l1, l2);
  return (hi + 0.05) / (lo + 0.05);
}

ColorScheme _scheme(Brightness brightness) => ColorScheme.fromSeed(
      seedColor: _seed,
      brightness: brightness,
      surface: brightness == Brightness.light ? const Color(0xFFFDFBF9) : const Color(0xFF121212),
    );

void main() {
  for (final brightness in Brightness.values) {
    group('$brightness contrast', () {
      final cs = _scheme(brightness);

      void checkText(String name, Color fg, Color bg) {
        final ratio = _contrast(fg, bg);
        expect(ratio, greaterThanOrEqualTo(4.5), reason: '$name ratio ${ratio.toStringAsFixed(2)}');
      }

      void checkUi(String name, Color fg, Color bg) {
        final ratio = _contrast(fg, bg);
        expect(ratio, greaterThanOrEqualTo(3.0), reason: '$name ratio ${ratio.toStringAsFixed(2)}');
      }

      test('text pairs reach WCAG AA', () {
        checkText('onSurface/surface', cs.onSurface, cs.surface);
        checkText('onPrimary/primary', cs.onPrimary, cs.primary);
        checkText('onPrimaryContainer/primaryContainer', cs.onPrimaryContainer, cs.primaryContainer);
        checkText('onSecondaryContainer/secondaryContainer', cs.onSecondaryContainer, cs.secondaryContainer);
        checkText('onSurfaceVariant/surface', cs.onSurfaceVariant, cs.surface);
        checkText('onError/error', cs.onError, cs.error);
        checkText('onErrorContainer/errorContainer', cs.onErrorContainer, cs.errorContainer);
      });

      test('non-text UI pairs reach WCAG AA', () {
        checkUi('outline/surface', cs.outline, cs.surface);
        checkUi('primary/surface', cs.primary, cs.surface);
        checkUi('error/surface', cs.error, cs.surface);
      });
    });
  }
}
