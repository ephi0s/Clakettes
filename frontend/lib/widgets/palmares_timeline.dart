import 'package:material_ui/material_ui.dart';

import '../l10n/app_localizations.dart';
import 'reusable_widgets.dart';

/// Línea de tiempo de premios agrupados por año.
class PalmaresTimeline extends StatelessWidget {
  final List<dynamic> palmares;
  final AppLocalizations l10n;

  const PalmaresTimeline({super.key, required this.palmares, required this.l10n});

  String _awardTitle(dynamic p) {
    if (p is Map) {
      for (final k in ['title', 'name', 'award_name', 'category', 'festival_name']) {
        final v = p[k];
        if (v != null && v.toString().isNotEmpty) return v.toString();
      }
      return p.toString();
    }
    return p.toString();
  }

  @override
  Widget build(BuildContext context) {
    final theme = Theme.of(context);
    final colorScheme = theme.colorScheme;
    if (palmares.isEmpty) {
      return Center(
        child: Padding(
          padding: const EdgeInsets.all(32),
          child: Text(
            l10n.profileNoAwards,
            style: theme.textTheme.bodyMedium?.copyWith(color: colorScheme.onSurfaceVariant),
          ),
        ),
      );
    }
    final Map<String, List<dynamic>> byYear = {};
    for (final p in palmares) {
      String year = '—';
      if (p is Map) {
        year = (p['year'] ?? p['edition_year'] ?? p['created_at']?.toString().substring(0, 4) ?? '—').toString();
      }
      byYear.putIfAbsent(year, () => []).add(p);
    }
    final years = byYear.keys.toList()..sort((a, b) => b.compareTo(a));
    return Column(
      crossAxisAlignment: CrossAxisAlignment.start,
      children: [
        for (final y in years) ...[
          SemanticHeader(text: y, style: theme.textTheme.titleMedium?.copyWith(color: colorScheme.primary)),
          const SizedBox(height: 8),
          for (int i = 0; i < byYear[y]!.length; i++)
            IntrinsicHeight(
              child: Row(
                crossAxisAlignment: CrossAxisAlignment.start,
                children: [
                  Column(
                    children: [
                      Container(width: 12, height: 12, decoration: BoxDecoration(shape: BoxShape.circle, color: colorScheme.primary)),
                      if (i < byYear[y]!.length - 1) Expanded(child: Container(width: 2, color: colorScheme.outlineVariant)),
                    ],
                  ),
                  const SizedBox(width: 12),
                  Expanded(
                    child: Card(
                      child: Padding(
                        padding: const EdgeInsets.all(12),
                        child: Text(_awardTitle(byYear[y]![i]), style: theme.textTheme.bodyMedium),
                      ),
                    ),
                  ),
                ],
              ),
            ),
          const SizedBox(height: 16),
        ],
      ],
    );
  }
}
