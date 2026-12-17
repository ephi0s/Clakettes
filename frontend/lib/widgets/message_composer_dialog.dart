import 'package:material_ui/material_ui.dart';

import '../l10n/app_localizations.dart';
import 'reusable_widgets.dart';

/// Diálogo para componer un mensaje directo. Devuelve el texto o null.
class MessageComposerDialog extends StatefulWidget {
  final AppLocalizations l10n;

  const MessageComposerDialog({super.key, required this.l10n});

  @override
  State<MessageComposerDialog> createState() => _MessageComposerDialogState();
}

class _MessageComposerDialogState extends State<MessageComposerDialog> {
  final controller = TextEditingController();

  @override
  void dispose() {
    controller.dispose();
    super.dispose();
  }

  @override
  Widget build(BuildContext context) {
    final l10n = widget.l10n;
    return AlertDialog(
      title: Text(l10n.messageButton),
      content: SemanticTextField(
        controller: controller,
        label: l10n.sendMessage,
        semanticLabel: l10n.sendMessage,
        maxLines: 3,
        textInputAction: TextInputAction.send,
        onSubmitted: (_) => Navigator.pop(context, controller.text.trim()),
      ),
      actions: [
        TextButton(onPressed: () => Navigator.pop(context), child: Text(l10n.cancel)),
        FilledButton(
          onPressed: () {
            final text = controller.text.trim();
            if (text.isEmpty) return;
            Navigator.pop(context, text);
          },
          child: Text(l10n.sendMessage),
        ),
      ],
    );
  }
}
