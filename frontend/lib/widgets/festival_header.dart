import 'package:material_ui/material_ui.dart';

import '../l10n/app_localizations.dart';
import '../models/festival_model.dart';
import '../services/api_service.dart';
import 'badges_row.dart';
import 'reusable_widgets.dart';

/// Cabecera del perfil de festival: portada, avatar, nombre, redes y métricas.
class FestivalHeader extends StatelessWidget {
  final Festival festival;
  final String bannerUrl;
  final String tagline;
  final Map<String, String> socialLinks;
  final int imageCount;
  final int locationCount;
  final int rulebookCount;
  final bool isLoggedIn;
  final bool isAdmin;
  final Future<void> Function(String url) onOpenWebsite;
  final AppLocalizations l10n;

  const FestivalHeader({
    super.key,
    required this.festival,
    required this.bannerUrl,
    required this.tagline,
    required this.socialLinks,
    required this.imageCount,
    required this.locationCount,
    required this.rulebookCount,
    required this.isLoggedIn,
    required this.isAdmin,
    required this.onOpenWebsite,
    required this.l10n,
  });

  @override
  Widget build(BuildContext context) {
    final theme = Theme.of(context);
    final colorScheme = theme.colorScheme;
    final f = festival;
    return Column(
      crossAxisAlignment: CrossAxisAlignment.center,
      children: [
        Stack(
          clipBehavior: Clip.none,
          children: [
            SizedBox(
              height: 180,
              width: double.infinity,
              child: ClipRRect(
                borderRadius: BorderRadius.circular(12),
                child: bannerUrl.isNotEmpty
                    ? Image.network(resolveMediaUrl(bannerUrl), fit: BoxFit.cover, errorBuilder: (_, __, ___) => Container(decoration: BoxDecoration(gradient: LinearGradient(colors: [colorScheme.primaryContainer, colorScheme.tertiaryContainer]))))
                    : Container(decoration: BoxDecoration(gradient: LinearGradient(colors: [colorScheme.primaryContainer, colorScheme.tertiaryContainer]))),
              ),
            ),
            Positioned(
              bottom: -40,
              left: 16,
              child: Container(
                decoration: BoxDecoration(shape: BoxShape.circle, border: Border.all(color: colorScheme.surface, width: 4)),
                child: Hero(
                  tag: 'festival_${f.id}',
                  child: ProfileAvatar(
                    imageUrl: resolveMediaUrl(f.logoUrl ?? ''),
                    fallbackText: f.name,
                    radius: 40,
                    backgroundColor: colorScheme.secondaryContainer,
                    foregroundColor: colorScheme.onSecondaryContainer,
                    fallbackIcon: Icons.festival,
                    semanticLabel: '${l10n.festivalProfile}: ${f.name}',
                  ),
                ),
              ),
            ),
          ],
        ),
        const SizedBox(height: 48),
        SemanticHeader(
          text: f.name,
          style: theme.textTheme.headlineMedium?.copyWith(
            fontWeight: FontWeight.bold,
          ),
          textAlign: TextAlign.center,
        ),
        if (tagline.isNotEmpty) ...[
          const SizedBox(height: 4),
          Text(tagline, style: theme.textTheme.bodyMedium?.copyWith(color: colorScheme.onSurfaceVariant), textAlign: TextAlign.center),
        ],
        const SizedBox(height: 8),
        _SocialLinksRow(links: socialLinks, onOpen: onOpenWebsite),
        const SizedBox(height: 8),
        Row(
          mainAxisAlignment: MainAxisAlignment.center,
          children: [
            _StatItem(value: '$imageCount', label: l10n.images),
            const SizedBox(width: 24),
            _StatItem(value: '$locationCount', label: l10n.festivalLocations),
            const SizedBox(width: 24),
            _StatItem(value: '$rulebookCount', label: l10n.rulebooks),
          ],
        ),
        const SizedBox(height: 8),
        StatusIndicator(
          isActive: f.isActive,
          activeLabel: l10n.active,
          inactiveLabel: l10n.inactive,
          useChip: true,
          semanticLabel: f.isActive ? l10n.active : l10n.inactive,
        ),
        const SizedBox(height: 16),
        if (f.id != null)
          ProfileBadges(
            festivalId: f.id,
            grantFestivalId: f.id,
            canManage: isLoggedIn,
            isAdmin: isAdmin,
          ),
      ],
    );
  }
}

class _StatItem extends StatelessWidget {
  final String value;
  final String label;
  const _StatItem({required this.value, required this.label});
  @override
  Widget build(BuildContext context) {
    final theme = Theme.of(context);
    return Column(
      children: [
        Text(value, style: theme.textTheme.titleLarge?.copyWith(fontWeight: FontWeight.bold)),
        Text(label, style: theme.textTheme.bodySmall?.copyWith(color: theme.colorScheme.onSurfaceVariant)),
      ],
    );
  }
}

class _SocialLinksRow extends StatelessWidget {
  final Map<String, String> links;
  final Future<void> Function(String url) onOpen;
  const _SocialLinksRow({required this.links, required this.onOpen});
  @override
  Widget build(BuildContext context) {
    final entries = links.entries.where((e) => e.value.trim().isNotEmpty).toList();
    if (entries.isEmpty) return const SizedBox.shrink();
    IconData iconFor(String key) {
      switch (key.toLowerCase()) {
        case 'website':
          return Icons.language;
        case 'instagram':
          return Icons.camera_alt;
        case 'x':
        case 'twitter':
          return Icons.alternate_email;
        case 'youtube':
          return Icons.play_circle;
        default:
          return Icons.link;
      }
    }

    return Wrap(
      spacing: 4,
      alignment: WrapAlignment.center,
      children: [for (final e in entries) IconButton(tooltip: e.key, icon: Icon(iconFor(e.key), size: 20), onPressed: () => onOpen(e.value))],
    );
  }
}
