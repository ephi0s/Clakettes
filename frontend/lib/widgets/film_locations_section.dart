import 'package:material_ui/material_ui.dart';

import '../l10n/app_localizations.dart';
import '../models/film_location_model.dart';
import '../models/location_model.dart';
import '../screens/location_detail_screen.dart';
import 'film_location_card.dart';

/// Sección con las localizaciones de rodaje de un cortometraje.
class FilmLocationsSection extends StatelessWidget {
  final List<FilmLocation> filmLocations;
  final Map<int, Location> locationCache;
  final bool isLoggedIn;
  final VoidCallback onAdd;
  final ValueChanged<FilmLocation> onRemove;
  final AppLocalizations l10n;

  const FilmLocationsSection({
    super.key,
    required this.filmLocations,
    required this.locationCache,
    required this.isLoggedIn,
    required this.onAdd,
    required this.onRemove,
    required this.l10n,
  });

  @override
  Widget build(BuildContext context) {
    final theme = Theme.of(context);
    final colorScheme = theme.colorScheme;
    return Container(
      padding: const EdgeInsets.all(16),
      decoration: BoxDecoration(
        color: colorScheme.surfaceContainerLow,
        borderRadius: BorderRadius.circular(12),
      ),
      child: Column(
        crossAxisAlignment: CrossAxisAlignment.start,
        children: [
          Row(
            children: [
              Icon(Icons.place, color: colorScheme.primary, size: 20),
              const SizedBox(width: 8),
              Expanded(
                child: Semantics(
                  header: true,
                  child: Text(l10n.filmLocations, style: theme.textTheme.titleSmall?.copyWith(color: colorScheme.primary)),
                ),
              ),
              if (isLoggedIn)
                Semantics(
                  label: l10n.addFilmLocation,
                  child: Tooltip(
                    message: l10n.addFilmLocation,
                    child: IconButton(
                      icon: Icon(Icons.add_location_alt, size: 20, color: colorScheme.primary),
                      onPressed: onAdd,
                      visualDensity: VisualDensity.compact,
                      padding: EdgeInsets.zero,
                      constraints: const BoxConstraints(),
                    ),
                  ),
                ),
            ],
          ),
          const SizedBox(height: 12),
          if (filmLocations.isEmpty)
            Semantics(
              label: l10n.noLocationsShotHere,
              child: Padding(
                padding: const EdgeInsets.symmetric(vertical: 8),
                child: Text(
                  l10n.noLocationsShotHere,
                  style: theme.textTheme.bodySmall?.copyWith(color: colorScheme.onSurfaceVariant),
                ),
              ),
            )
          else
            ...filmLocations.map((fl) => FilmLocationCard(
                  filmLocation: fl,
                  location: locationCache[fl.locationId],
                  onTap: () {
                    Navigator.push(
                      context,
                      MaterialPageRoute(builder: (_) => LocationDetailScreen(locationId: fl.locationId)),
                    );
                  },
                  onRemove: isLoggedIn ? () => onRemove(fl) : null,
                  showActions: isLoggedIn,
                )),
        ],
      ),
    );
  }
}
