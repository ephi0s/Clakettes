import 'package:material_ui/material_ui.dart';

import '../l10n/app_localizations.dart';

/// Diálogo para componer un contacto vCard y enviarlo como mensaje.
class VcardDialog extends StatefulWidget {
  const VcardDialog({super.key});

  @override
  State<VcardDialog> createState() => _VcardDialogState();
}

class _VcardDialogState extends State<VcardDialog> {
  final _nameCtrl = TextEditingController();
  final _phoneCtrl = TextEditingController();
  final _emailCtrl = TextEditingController();
  late AppLocalizations l10n;

  @override
  void didChangeDependencies() { super.didChangeDependencies(); l10n = AppLocalizations.of(context)!; }

  @override
  void dispose() { _nameCtrl.dispose(); _phoneCtrl.dispose(); _emailCtrl.dispose(); super.dispose(); }

  @override
  Widget build(BuildContext context) {
    l10n = AppLocalizations.of(context)!;
    return AlertDialog(
      title: Row(children: [const Icon(Icons.contact_page), const SizedBox(width: 8), Text(l10n.sendContact)]),
      content: Column(mainAxisSize: MainAxisSize.min, children: [
        TextField(controller: _nameCtrl, decoration: InputDecoration(labelText: l10n.name)),
        const SizedBox(height: 8),
        TextField(controller: _phoneCtrl, decoration: InputDecoration(labelText: l10n.phone), keyboardType: TextInputType.phone),
        const SizedBox(height: 8),
        TextField(controller: _emailCtrl, decoration: InputDecoration(labelText: l10n.email), keyboardType: TextInputType.emailAddress),
      ]),
      actions: [
        TextButton(onPressed: () => Navigator.pop(context), child: Text(l10n.cancel)),
        FilledButton(onPressed: () {
          if (_nameCtrl.text.trim().isEmpty) return;
          Navigator.pop(context, {'name': _nameCtrl.text.trim(), 'phone': _phoneCtrl.text.trim(), 'email': _emailCtrl.text.trim()});
        }, child: Text(l10n.send)),
      ],
    );
  }
}

/// Diálogo para componer un evento iCal y enviarlo como mensaje.
class IcalDialog extends StatefulWidget {
  const IcalDialog({super.key});

  @override
  State<IcalDialog> createState() => _IcalDialogState();
}

class _IcalDialogState extends State<IcalDialog> {
  final _titleCtrl = TextEditingController();
  final _startCtrl = TextEditingController();
  final _endCtrl = TextEditingController();
  final _descCtrl = TextEditingController();
  late AppLocalizations l10n;

  @override
  void didChangeDependencies() { super.didChangeDependencies(); l10n = AppLocalizations.of(context)!; }

  @override
  void dispose() { _titleCtrl.dispose(); _startCtrl.dispose(); _endCtrl.dispose(); _descCtrl.dispose(); super.dispose(); }

  @override
  Widget build(BuildContext context) {
    l10n = AppLocalizations.of(context)!;
    return AlertDialog(
      title: Row(children: [const Icon(Icons.calendar_today), const SizedBox(width: 8), Text(l10n.sendEvent)]),
      content: Column(mainAxisSize: MainAxisSize.min, children: [
        TextField(controller: _titleCtrl, decoration: InputDecoration(labelText: l10n.title)),
        const SizedBox(height: 8),
        TextField(controller: _startCtrl, decoration: InputDecoration(labelText: l10n.startDateHint)),
        const SizedBox(height: 8),
        TextField(controller: _endCtrl, decoration: InputDecoration(labelText: l10n.endDateHint)),
        const SizedBox(height: 8),
        TextField(controller: _descCtrl, decoration: InputDecoration(labelText: l10n.description), maxLines: 2),
      ]),
      actions: [
        TextButton(onPressed: () => Navigator.pop(context), child: Text(l10n.cancel)),
        FilledButton(onPressed: () {
          if (_titleCtrl.text.trim().isEmpty) return;
          Navigator.pop(context, {'title': _titleCtrl.text.trim(), 'start': _startCtrl.text.trim(), 'end': _endCtrl.text.trim(), 'description': _descCtrl.text.trim()});
        }, child: Text(l10n.send)),
      ],
    );
  }
}
