import 'package:material_ui/material_ui.dart';

import '../l10n/app_localizations.dart';
import '../models/user_alias_model.dart';

/// Diálogo de creación/edición de alias. Devuelve los campos elegidos.
class UserAliasDialog extends StatefulWidget {
  final UserAlias? existing;
  final AppLocalizations l10n;

  const UserAliasDialog({super.key, this.existing, required this.l10n});

  @override
  State<UserAliasDialog> createState() => _UserAliasDialogState();
}

class _UserAliasDialogState extends State<UserAliasDialog> {
  late final TextEditingController aliasController;
  late String contextValue;
  late bool isPublic;
  late String visibility;

  @override
  void initState() {
    super.initState();
    final existing = widget.existing;
    aliasController = TextEditingController(text: existing?.alias ?? '');
    contextValue = existing?.context ?? 'global';
    isPublic = existing?.isPublic ?? true;
    visibility = existing?.visibilityScope ?? 'festival_only';
  }

  @override
  void dispose() {
    aliasController.dispose();
    super.dispose();
  }

  @override
  Widget build(BuildContext context) {
    final l10n = widget.l10n;
    return AlertDialog(
      title: Text(widget.existing != null ? l10n.editAlias : l10n.createAlias),
      content: SingleChildScrollView(
        child: Column(
          mainAxisSize: MainAxisSize.min,
          children: [
            TextField(controller: aliasController, decoration: InputDecoration(labelText: l10n.aliasName)),
            const SizedBox(height: 12),
            DropdownButtonFormField<String>(
              initialValue: contextValue,
              decoration: InputDecoration(labelText: l10n.aliasContext),
              items: ['global', 'festival', 'shortfilm', 'chat', 'public_profile', 'credits']
                  .map((c) => DropdownMenuItem(value: c, child: Text(c)))
                  .toList(),
              onChanged: (v) => setState(() => contextValue = v!),
            ),
            SwitchListTile(
              title: Text(l10n.aliasPublic),
              value: isPublic,
              onChanged: (v) => setState(() => isPublic = v),
              contentPadding: EdgeInsets.zero,
            ),
            DropdownButtonFormField<String>(
              initialValue: visibility,
              decoration: InputDecoration(labelText: l10n.aliasVisibility),
              items: ['festival_only', 'all_associated', 'selected']
                  .map((v) => DropdownMenuItem(value: v, child: Text(v)))
                  .toList(),
              onChanged: (v) => setState(() => visibility = v!),
            ),
          ],
        ),
      ),
      actions: [
        TextButton(onPressed: () => Navigator.pop(context, null), child: Text(l10n.cancel)),
        ElevatedButton(
          onPressed: () {
            final alias = aliasController.text.trim();
            if (alias.isEmpty) return;
            Navigator.pop(context, {
              'alias': alias,
              'context': contextValue,
              'is_public': isPublic,
              'visibility_scope': visibility,
            });
          },
          child: Text(l10n.save),
        ),
      ],
    );
  }
}
