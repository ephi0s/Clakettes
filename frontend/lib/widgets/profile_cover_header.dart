import 'package:material_ui/material_ui.dart';

import '../l10n/app_localizations.dart';
import '../models/user_model.dart';
import '../services/api_service.dart';
import '../services/url_launcher_service.dart';
import 'reusable_widgets.dart';

/// Cabecera del perfil de usuario: portada, avatar, datos y acciones.
class ProfileCoverHeader extends StatelessWidget {
  final User user;
  final String banner;
  final bool canEdit;
  final String tagline;
  final Map<String, String> socialLinks;
  final int palmaresCount;
  final int rolesCount;
  final int aliasesCount;
  final bool isOwnProfile;
  final bool isFollowing;
  final bool followLoading;
  final VoidCallback onEditBanner;
  final VoidCallback onToggleFollow;
  final VoidCallback onOpenMessage;
  final VoidCallback onEditProfile;
  final AppLocalizations l10n;

  const ProfileCoverHeader({
    super.key,
    required this.user,
    required this.banner,
    required this.canEdit,
    required this.tagline,
    required this.socialLinks,
    required this.palmaresCount,
    required this.rolesCount,
    required this.aliasesCount,
    required this.isOwnProfile,
    required this.isFollowing,
    required this.followLoading,
    required this.onEditBanner,
    required this.onToggleFollow,
    required this.onOpenMessage,
    required this.onEditProfile,
    required this.l10n,
  });

  @override
  Widget build(BuildContext context) {
    final theme = Theme.of(context);
    final colorScheme = theme.colorScheme;
    return Column(
      children: [
        Stack(
          clipBehavior: Clip.none,
          children: [
            SizedBox(
              height: 180,
              width: double.infinity,
              child: banner.isNotEmpty
                  ? Image.network(resolveMediaUrl(banner), fit: BoxFit.cover, errorBuilder: (_, __, ___) => Container(decoration: BoxDecoration(gradient: LinearGradient(colors: [colorScheme.primaryContainer, colorScheme.tertiaryContainer]))))
                  : Container(decoration: BoxDecoration(gradient: LinearGradient(colors: [colorScheme.primaryContainer, colorScheme.tertiaryContainer]))),
            ),
            if (canEdit)
              Positioned(
                top: 8,
                right: 8,
                child: Material(
                  color: colorScheme.surfaceContainerHighest,
                  borderRadius: BorderRadius.circular(24),
                  elevation: 4,
                  child: Tooltip(
                    message: l10n.edit,
                    child: InkWell(
                      borderRadius: BorderRadius.circular(24),
                      onTap: onEditBanner,
                      child: const Padding(padding: EdgeInsets.all(10), child: Icon(Icons.edit, size: 20)),
                    ),
                  ),
                ),
              ),
            Positioned(
              bottom: -45,
              left: 24,
              child: Container(
                decoration: BoxDecoration(shape: BoxShape.circle, border: Border.all(color: colorScheme.surface, width: 4)),
                child: Hero(
                  tag: 'user_${user.id}',
                  child: ProfileAvatar(
                    imageUrl: user.avatarUrl,
                    fallbackText: user.fullName ?? user.username,
                    radius: 45,
                    backgroundColor: colorScheme.primaryContainer,
                    foregroundColor: colorScheme.onPrimaryContainer,
                    semanticLabel: '${l10n.viewProfile}: ${user.fullName ?? user.username}',
                  ),
                ),
              ),
            ),
          ],
        ),
        const SizedBox(height: 53),
        Padding(
          padding: const EdgeInsets.symmetric(horizontal: 24),
          child: Column(
            crossAxisAlignment: CrossAxisAlignment.start,
            children: [
              Text(user.fullName ?? user.username, style: theme.textTheme.headlineSmall?.copyWith(fontWeight: FontWeight.bold)),
              Text('@${user.username}', style: theme.textTheme.titleMedium?.copyWith(color: theme.colorScheme.onSurfaceVariant)),
              if (tagline.isNotEmpty) ...[
                const SizedBox(height: 4),
                Text(tagline, style: theme.textTheme.bodyMedium?.copyWith(color: theme.colorScheme.onSurfaceVariant)),
              ],
              const SizedBox(height: 8),
              _SocialLinksRow(links: socialLinks),
              const SizedBox(height: 12),
              Row(
                children: [
                  _StatItem(value: '$palmaresCount', label: l10n.awards),
                  const SizedBox(width: 24),
                  _StatItem(value: '$rolesCount', label: l10n.festivals),
                  const SizedBox(width: 24),
                  _StatItem(value: '$aliasesCount', label: l10n.profileAlias),
                ],
              ),
              const SizedBox(height: 12),
              if (!isOwnProfile)
                Row(
                  children: [
                    FilledButton.icon(icon: Icon(isFollowing ? Icons.person_remove : Icons.person_add, size: 18), label: Text(isFollowing ? l10n.following : l10n.follow), onPressed: followLoading ? null : onToggleFollow),
                    const SizedBox(width: 8),
                    OutlinedButton.icon(icon: const Icon(Icons.message, size: 18), label: Text(l10n.messageButton), onPressed: onOpenMessage),
                  ],
                )
              else if (canEdit)
                OutlinedButton.icon(icon: const Icon(Icons.edit, size: 18), label: Text(l10n.edit), onPressed: onEditProfile),
            ],
          ),
        ),
        const SizedBox(height: 8),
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
      crossAxisAlignment: CrossAxisAlignment.start,
      children: [
        Text(value, style: theme.textTheme.titleLarge?.copyWith(fontWeight: FontWeight.bold)),
        Text(label, style: theme.textTheme.bodySmall?.copyWith(color: theme.colorScheme.onSurfaceVariant)),
      ],
    );
  }
}

class _SocialLinksRow extends StatelessWidget {
  final Map<String, String> links;
  const _SocialLinksRow({required this.links});
  Future<void> _open(String url) => openUrl(url);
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
      children: [
        for (final e in entries)
          IconButton(
            tooltip: e.key,
            icon: Icon(iconFor(e.key), size: 20),
            onPressed: () => _open(e.value),
          ),
      ],
    );
  }
}
