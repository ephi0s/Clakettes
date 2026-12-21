import 'package:material_ui/material_ui.dart';

import '../l10n/app_localizations.dart';
import '../services/api_service.dart';
import 'palmares_timeline.dart';

/// Pestaña de premios de un usuario: carga sus datos y muestra la línea temporal.
class PalmaresTab extends StatefulWidget {
  final int userId;
  final AppLocalizations l10n;
  final ValueChanged<int>? onCountChanged;

  const PalmaresTab({super.key, required this.userId, required this.l10n, this.onCountChanged});

  @override
  State<PalmaresTab> createState() => _PalmaresTabState();
}

class _PalmaresTabState extends State<PalmaresTab> {
  List<dynamic> _items = [];

  @override
  void initState() {
    super.initState();
    _load();
  }

  Future<void> _load() async {
    try {
      final data = await ApiService().request('GET', '/users/${widget.userId}/awards/');
      final items = data is List ? data : (data is Map && data['items'] is List ? data['items'] as List : <dynamic>[]);
      if (mounted) {
        setState(() => _items = items);
        widget.onCountChanged?.call(items.length);
      }
    } catch (_) {}
  }

  @override
  Widget build(BuildContext context) {
    return PalmaresTimeline(palmares: _items, l10n: widget.l10n);
  }
}
