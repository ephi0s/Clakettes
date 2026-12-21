import 'package:material_ui/material_ui.dart';

import '../l10n/app_localizations.dart';

/// Diálogo para elegir un rol de usuario. Devuelve el rol o null.
class RolePickerDialog extends StatefulWidget {
  final List<String> roles;
  final AppLocalizations l10n;

  const RolePickerDialog({super.key, required this.roles, required this.l10n});

  @override
  State<RolePickerDialog> createState() => _RolePickerDialogState();
}

class _RolePickerDialogState extends State<RolePickerDialog> {
  String? selected;

  @override
  Widget build(BuildContext context) {
    final l10n = widget.l10n;
    return AlertDialog(
      title: Text(l10n.profileAssignRole),
      content: DropdownButtonFormField<String>(
        initialValue: selected,
        decoration: InputDecoration(labelText: l10n.role, border: const OutlineInputBorder()),
        items: widget.roles.map((r) {
          String label;
          try {
            label = l10n.getRoleTranslation(r);
          } catch (_) {
            label = r;
          }
          return DropdownMenuItem(value: r, child: Text(label));
        }).toList(),
        onChanged: (v) => setState(() => selected = v),
      ),
      actions: [
        TextButton(onPressed: () => Navigator.pop(context), child: Text(l10n.cancel)),
        ElevatedButton(
          onPressed: () {
            if (selected == null) return;
            Navigator.pop(context, selected);
          },
          child: Text(l10n.save),
        ),
      ],
    );
  }
}
