import 'package:material_ui/material_ui.dart';

import '../l10n/app_localizations.dart';
import '../models/user_model.dart';
import '../services/locale_service.dart';
import 'reusable_widgets.dart';

/// Tarjeta con los ajustes de privacidad y estado del perfil.
class PrivacySettingsCard extends StatelessWidget {
  final User user;
  final bool isPublic;
  final bool isPublicEmail;
  final bool isPublicBio;
  final bool isPublicLocation;
  final bool isEditing;
  final ValueChanged<bool> onPublicChanged;
  final ValueChanged<bool> onEmailChanged;
  final ValueChanged<bool> onBioChanged;
  final ValueChanged<bool> onLocationChanged;
  final VoidCallback onLanguageTap;
  final AppLocalizations l10n;

  const PrivacySettingsCard({
    super.key,
    required this.user,
    required this.isPublic,
    required this.isPublicEmail,
    required this.isPublicBio,
    required this.isPublicLocation,
    required this.isEditing,
    required this.onPublicChanged,
    required this.onEmailChanged,
    required this.onBioChanged,
    required this.onLocationChanged,
    required this.onLanguageTap,
    required this.l10n,
  });

  @override
  Widget build(BuildContext context) {
    final colorScheme = Theme.of(context).colorScheme;
    return Material(
      color: colorScheme.surfaceContainerLow,
      borderRadius: BorderRadius.circular(12),
      clipBehavior: Clip.antiAlias,
      child: Padding(
        padding: const EdgeInsets.all(16),
        child: Column(
          crossAxisAlignment: CrossAxisAlignment.start,
          children: [
            SemanticHeader(text: l10n.privacySettings, style: Theme.of(context).textTheme.titleMedium),
            const SizedBox(height: 16),
            SwitchListTile(title: Text(l10n.publicProfile), subtitle: Text(isPublic ? l10n.visibleToAll : l10n.onlyVisibleToYou), value: isPublic, onChanged: isEditing ? onPublicChanged : null, secondary: Icon(isPublic ? Icons.public : Icons.lock), contentPadding: EdgeInsets.zero),
            SwitchListTile(title: Text(l10n.showEmail), subtitle: Text(isPublicEmail ? l10n.visibleToAll : l10n.onlyVisibleToYou), value: isPublicEmail, onChanged: isEditing ? onEmailChanged : null, secondary: Icon(isPublicEmail ? Icons.email : Icons.email_outlined), contentPadding: EdgeInsets.zero),
            SwitchListTile(title: Text(l10n.showBio), subtitle: Text(isPublicBio ? l10n.visibleToAll : l10n.onlyVisibleToYou), value: isPublicBio, onChanged: isEditing ? onBioChanged : null, secondary: Icon(isPublicBio ? Icons.description : Icons.description_outlined), contentPadding: EdgeInsets.zero),
            SwitchListTile(title: Text(l10n.showLocation), subtitle: Text(isPublicLocation ? l10n.visibleToAll : l10n.onlyVisibleToYou), value: isPublicLocation, onChanged: isEditing ? onLocationChanged : null, secondary: Icon(isPublicLocation ? Icons.location_on : Icons.location_off), contentPadding: EdgeInsets.zero),
            const Divider(height: 24),
            ListTile(
              leading: const Icon(Icons.language),
              title: Text(l10n.language),
              subtitle: Text(LocaleService.localeNames[LocaleService.instance.currentLocale?.languageCode ?? 'en'] ?? 'English'),
              contentPadding: EdgeInsets.zero,
              onTap: onLanguageTap,
            ),
            const Divider(height: 24),
            InfoRow(icon: user.isActive ? Icons.check_circle : Icons.cancel, semanticLabel: user.isActive ? l10n.active : l10n.inactive, text: user.isActive ? l10n.active : l10n.inactive, iconColor: user.isActive ? colorScheme.primary : colorScheme.onSurfaceVariant),
          ],
        ),
      ),
    );
  }
}
