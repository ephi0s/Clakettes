import 'package:file_picker/file_picker.dart';
import 'package:material_ui/material_ui.dart';

import '../l10n/app_localizations.dart';
import 'reusable_widgets.dart';

/// Diálogo para solicitar la verificación de una etiqueta de participante.
///
/// Devuelve `{method, notes, document_file}` o `null` si se cancela.
class TagVerificationRequestDialog extends StatefulWidget {
  final AppLocalizations l10n;

  const TagVerificationRequestDialog({super.key, required this.l10n});

  @override
  State<TagVerificationRequestDialog> createState() => _TagVerificationRequestDialogState();
}

class _TagVerificationRequestDialogState extends State<TagVerificationRequestDialog> {
  final notesCtl = TextEditingController();
  String method = 'document';
  PlatformFile? documentFile;

  @override
  void dispose() {
    notesCtl.dispose();
    super.dispose();
  }

  @override
  Widget build(BuildContext context) {
    final l10n = widget.l10n;
    return AlertDialog(
      title: Text(l10n.requestVerification),
      content: Column(
        mainAxisSize: MainAxisSize.min,
        children: [
          DropdownButtonFormField<String>(
            initialValue: method,
            decoration: InputDecoration(labelText: l10n.verificationMethod),
            items: [
              DropdownMenuItem(value: 'self_declared', child: Text(l10n.methodSelfDeclared)),
              DropdownMenuItem(value: 'document', child: Text(l10n.methodDocument)),
              DropdownMenuItem(value: 'external', child: Text(l10n.methodExternal)),
              DropdownMenuItem(value: 'other', child: Text(l10n.methodOther)),
            ],
            onChanged: (v) => setState(() => method = v ?? 'document'),
          ),
          const SizedBox(height: 8),
          SemanticTextField(
            controller: notesCtl,
            label: l10n.verificationNotesLabel,
            semanticLabel: l10n.verificationNotesLabel,
            maxLines: 2,
          ),
          if (method == 'document') ...[
            const SizedBox(height: 8),
            OutlinedButton.icon(
              icon: const Icon(Icons.upload_file_outlined),
              label: Text(l10n.uploadDocument),
              onPressed: () async {
                final files = await FilePicker.pickFiles(
                  type: FileType.custom,
                  allowedExtensions: ['pdf'],
                );
                if (files.isNotEmpty) {
                  setState(() => documentFile = files.single);
                }
              },
            ),
            if (documentFile != null)
              Padding(
                padding: const EdgeInsets.only(top: 4),
                child: Text(documentFile!.name,
                    style: Theme.of(context).textTheme.bodySmall),
              ),
          ],
        ],
      ),
      actions: [
        TextButton(onPressed: () => Navigator.pop(context, null), child: Text(l10n.cancel)),
        FilledButton(
          onPressed: () => Navigator.pop(context, {
            'method': method,
            'notes': notesCtl.text.trim(),
            'document_file': documentFile,
          }),
          child: Text(l10n.save),
        ),
      ],
    );
  }
}
