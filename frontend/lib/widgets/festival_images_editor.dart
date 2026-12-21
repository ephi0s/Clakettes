import 'package:material_ui/material_ui.dart';

import '../l10n/app_localizations.dart';
import '../services/api_service.dart';
import 'reusable_widgets.dart';

/// Galería editable de imágenes de un festival.
class FestivalImagesEditor extends StatelessWidget {
  final List<String> images;
  final VoidCallback onAdd;
  final ValueChanged<String> onRemove;
  final AppLocalizations l10n;

  const FestivalImagesEditor({
    super.key,
    required this.images,
    required this.onAdd,
    required this.onRemove,
    required this.l10n,
  });

  @override
  Widget build(BuildContext context) {
    final theme = Theme.of(context);
    final colorScheme = theme.colorScheme;
    return Column(
      crossAxisAlignment: CrossAxisAlignment.start,
      children: [
        SemanticHeader(
          text: l10n.images,
          style: theme.textTheme.titleSmall?.copyWith(color: colorScheme.primary),
        ),
        const SizedBox(height: 12),
        if (images.isNotEmpty)
          SizedBox(
            height: 120,
            child: ListView.separated(
              scrollDirection: Axis.horizontal,
              itemCount: images.length,
              separatorBuilder: (_, __) => const SizedBox(width: 8),
              itemBuilder: (_, i) => ClipRRect(
                borderRadius: BorderRadius.circular(8),
                child: Stack(
                  children: [
                    Image.network(
                      resolveMediaUrl(images[i]),
                      width: 120,
                      height: 120,
                      cacheWidth: (120 * MediaQuery.devicePixelRatioOf(context)).round(),
                      cacheHeight: (120 * MediaQuery.devicePixelRatioOf(context)).round(),
                      fit: BoxFit.cover,
                      errorBuilder: (_, __, ___) => Container(
                        width: 120,
                        height: 120,
                        color: colorScheme.surfaceContainerHighest,
                        child: Icon(Icons.broken_image, color: colorScheme.onSurfaceVariant),
                      ),
                    ),
                    Positioned(
                      top: 4,
                      right: 4,
                      child: Material(
                        color: Colors.black54,
                        borderRadius: BorderRadius.circular(16),
                        child: InkWell(
                          borderRadius: BorderRadius.circular(16),
                          onTap: () => onRemove(images[i]),
                          child: const Padding(
                            padding: EdgeInsets.all(4),
                            child: Icon(Icons.close, color: Colors.white, size: 18),
                          ),
                        ),
                      ),
                    ),
                  ],
                ),
              ),
            ),
          )
        else
          Padding(
            padding: const EdgeInsets.only(bottom: 8),
            child: Text(
              l10n.noImages,
              style: theme.textTheme.bodyMedium?.copyWith(color: colorScheme.onSurfaceVariant),
            ),
          ),
        const SizedBox(height: 8),
        OutlinedButton.icon(
          icon: const Icon(Icons.add_photo_alternate),
          label: Text(l10n.addImage),
          onPressed: onAdd,
        ),
      ],
    );
  }
}
