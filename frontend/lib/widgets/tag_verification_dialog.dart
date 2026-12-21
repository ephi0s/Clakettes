import 'package:material_ui/material_ui.dart';

import '../l10n/app_localizations.dart';
import 'reusable_widgets.dart';

/// Diálogo para verificar una etiqueta de participante. Devuelve estado y notas.
class TagVerificationDialog extends StatefulWidget {
  final String? initialNotes;
  final AppLocalizations l10n;

  const TagVerificationDialog({super.key, this.initialNotes, required this.l10n});

  @override
  State<TagVerificationDialog> createState() => _TagVerificationDialogState();
}

class _TagVerificationDialogState extends State<TagVerificationDialog> {
  late final TextEditingController notesCtl;
  String status = 'verified';

  @override
  void initState() {
    super.initState();
    notesCtl = TextEditingController(text: widget.initialNotes ?? '');
  }

  @override
  void dispose() {
    notesCtl.dispose();
    super.dispose();
  }

  @override
  Widget build(BuildContext context) {
    final l10n = widget.l10n;
    return AlertDialog(
      title: Text(l10n.tagVerificationTitle),
      content: Column(
        mainAxisSize: MainAxisSize.min,
        children: [
          DropdownButtonFormField<String>(
            initialValue: status,
            decoration: InputDecoration(labelText: l10n.status),
            items: [
              DropdownMenuItem(value: 'verified', child: Text(l10n.verified)),
              DropdownMenuItem(value: 'rejected', child: Text(l10n.verificationRejected)),
              DropdownMenuItem(value: 'pending', child: Text(l10n.verificationPending)),
            ],
            onChanged: (v) => setState(() => status = v ?? 'verified'),
          ),
          const SizedBox(height: 8),
          SemanticTextField(
            controller: notesCtl,
            label: l10n.verificationNotesLabel,
            semanticLabel: l10n.verificationNotesLabel,
            maxLines: 2,
          ),
        ],
      ),
      actions: [
        TextButton(onPressed: () => Navigator.pop(context, null), child: Text(l10n.cancel)),
        FilledButton(
          onPressed: () => Navigator.pop(context, {'status': status, 'notes': notesCtl.text.trim()}),
          child: Text(l10n.save),
        ),
      ],
    );
  }
}
