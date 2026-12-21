import 'package:material_ui/material_ui.dart';

import '../l10n/app_localizations.dart';

/// Tarjeta con las acciones RGPD de exportar y borrar la cuenta propia.
class PrivacyDataCard extends StatelessWidget {
  final VoidCallback onExport;
  final VoidCallback onDelete;
  final AppLocalizations l10n;

  const PrivacyDataCard({
    super.key,
    required this.onExport,
    required this.onDelete,
    required this.l10n,
  });

  @override
  Widget build(BuildContext context) {
    final theme = Theme.of(context);
    return Card(
      child: Padding(
        padding: const EdgeInsets.all(16),
        child: Column(
          crossAxisAlignment: CrossAxisAlignment.start,
          children: [
            Text(l10n.translate('privacyAndData'), style: theme.textTheme.titleMedium),
            const SizedBox(height: 12),
            Wrap(
              spacing: 12,
              runSpacing: 8,
              children: [
                OutlinedButton.icon(
                  icon: const Icon(Icons.download),
                  label: Text(l10n.translate('exportMyData')),
                  onPressed: onExport,
                ),
                OutlinedButton.icon(
                  icon: const Icon(Icons.delete_forever),
                  label: Text(l10n.translate('deleteMyAccount')),
                  onPressed: onDelete,
                  style: OutlinedButton.styleFrom(foregroundColor: Colors.red),
                ),
              ],
            ),
          ],
        ),
      ),
    );
  }
}
