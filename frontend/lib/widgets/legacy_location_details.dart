import 'package:flutter_map/flutter_map.dart';
import 'package:latlong2/latlong.dart';
import 'package:material_ui/material_ui.dart';

import '../l10n/app_localizations.dart';
import 'location_cards.dart';
import 'reusable_widgets.dart';

/// Hoja inferior con los detalles de un punto heredado y un mini mapa.
class LegacyLocationDetailsSheet extends StatelessWidget {
  final LegacyLocation location;
  final AppLocalizations l10n;
  final VoidCallback onOpenInMaps;

  const LegacyLocationDetailsSheet({
    super.key,
    required this.location,
    required this.l10n,
    required this.onOpenInMaps,
  });

  Widget _legacyIcon(BuildContext context, String type) {
    final cs = Theme.of(context).colorScheme;
    final color = type == 'User' ? cs.secondary : cs.primary;
    final icon = type == 'User' ? Icons.person : Icons.festival;
    return Container(
      padding: const EdgeInsets.all(8),
      decoration: BoxDecoration(color: color.withAlpha(25), shape: BoxShape.circle),
      child: Icon(icon, color: color, size: 20),
    );
  }

  @override
  Widget build(BuildContext context) {
    final theme = Theme.of(context);
    final cs = theme.colorScheme;
    return SafeArea(
      child: Padding(
        padding: const EdgeInsets.fromLTRB(16, 16, 16, 24),
        child: Column(
          mainAxisSize: MainAxisSize.min,
          crossAxisAlignment: CrossAxisAlignment.start,
          children: [
            Row(
              children: [
                _legacyIcon(context, location.type),
                const SizedBox(width: 12),
                Expanded(
                  child: Semantics(
                    header: true,
                    child: Text(location.name, style: theme.textTheme.titleLarge),
                  ),
                ),
              ],
            ),
            const SizedBox(height: 16),
            InfoRow(
              icon: Icons.category,
              semanticLabel: '${l10n.location}: ${l10n.getLocationTypeTranslation(location.type)}',
              text: l10n.getLocationTypeTranslation(location.type),
            ),
            const SizedBox(height: 8),
            SizedBox(
              height: 150,
              child: ClipRRect(
                borderRadius: BorderRadius.circular(12),
                child: Stack(
                  children: [
                    FlutterMap(
                      options: MapOptions(
                        initialCenter: LatLng(location.latitude, location.longitude),
                        initialZoom: 13,
                        interactionOptions: const InteractionOptions(flags: InteractiveFlag.all),
                      ),
                      children: [
                        TileLayer(
                          urlTemplate: 'https://tile.openstreetmap.org/{z}/{x}/{y}.png',
                          userAgentPackageName: 'com.clakettes.app',
                        ),
                        MarkerLayer(
                          markers: [
                            Marker(
                              point: LatLng(location.latitude, location.longitude),
                              width: 80,
                              height: 80,
                              child: Icon(Icons.place, color: cs.primary, size: 40),
                            ),
                          ],
                        ),
                      ],
                    ),
                    Positioned(
                      top: 8,
                      right: 8,
                      child: Material(
                        color: cs.surfaceContainerHighest,
                        borderRadius: BorderRadius.circular(24),
                        elevation: 4,
                        child: InkWell(
                          borderRadius: BorderRadius.circular(24),
                          onTap: () {
                            Navigator.pop(context);
                            onOpenInMaps();
                          },
                          child: Padding(
                            padding: const EdgeInsets.all(10),
                            child: Icon(Icons.directions, color: cs.primary, size: 22),
                          ),
                        ),
                      ),
                    ),
                  ],
                ),
              ),
            ),
            if (location.subtitle != null) ...[
              const SizedBox(height: 8),
              InfoRow(
                icon: Icons.description,
                semanticLabel: '${l10n.description}: ${location.subtitle}',
                text: location.subtitle!,
              ),
            ],
          ],
        ),
      ),
    );
  }
}
