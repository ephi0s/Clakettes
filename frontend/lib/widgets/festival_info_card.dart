import 'package:material_ui/material_ui.dart';

import '../l10n/app_localizations.dart';
import '../models/festival_model.dart';
import 'profile_location_map.dart';
import 'reusable_widgets.dart';

/// Tarjeta con descripción, contacto y mapa de un festival.
class FestivalInfoCard extends StatelessWidget {
  final Festival festival;
  final AppLocalizations l10n;
  final ValueChanged<String> onOpenWebsite;
  final void Function(double lat, double lng, String label) onOpenInMaps;

  const FestivalInfoCard({
    super.key,
    required this.festival,
    required this.l10n,
    required this.onOpenWebsite,
    required this.onOpenInMaps,
  });

  @override
  Widget build(BuildContext context) {
    final theme = Theme.of(context);
    final colorScheme = theme.colorScheme;
    final f = festival;
    return Container(
      padding: const EdgeInsets.all(16),
      decoration: BoxDecoration(
        color: colorScheme.surfaceContainerLow,
        borderRadius: BorderRadius.circular(12),
      ),
      child: Column(
        crossAxisAlignment: CrossAxisAlignment.start,
        children: [
          if (f.description != null) ...[
            SemanticHeader(
              text: l10n.description,
              style: theme.textTheme.titleSmall?.copyWith(
                color: colorScheme.primary,
              ),
            ),
            const SizedBox(height: 8),
            Semantics(
              label: '${l10n.description}: ${f.description}',
              child: Text(
                f.description!,
                style: theme.textTheme.bodyLarge,
              ),
            ),
            const SizedBox(height: 24),
          ],
          InfoRow(
            icon: Icons.location_on,
            semanticLabel: '${l10n.location}: ${f.location ?? '-'}',
            text: f.location ?? '-',
          ),
          if (f.website != null) ...[
            const SizedBox(height: 12),
            InfoRow(
              icon: Icons.language,
              semanticLabel: '${l10n.website}: ${f.website!}',
              text: f.website!,
              onTap: () => onOpenWebsite(f.website!),
            ),
          ],
          if (f.latitude != null && f.longitude != null) ...[
            const SizedBox(height: 16),
            ProfileLocationMap(
              latitude: f.latitude!,
              longitude: f.longitude!,
              label: f.name,
              onOpenInMaps: onOpenInMaps,
              openLabel: l10n.openInMaps,
            ),
          ],
        ],
      ),
    );
  }
}
