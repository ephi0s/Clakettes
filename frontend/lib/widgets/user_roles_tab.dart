import 'dart:convert';

import 'package:material_ui/material_ui.dart';

import '../l10n/app_localizations.dart';
import '../services/api_service.dart';
import 'reusable_widgets.dart';
import 'role_picker_dialog.dart';

/// Pestaña de roles de un usuario: carga sus datos y ejecuta las acciones.
class UserRolesTab extends StatefulWidget {
  final int userId;
  final bool canEdit;
  final String Function(dynamic role) roleLabel;
  final AppLocalizations l10n;
  final ValueChanged<int>? onCountChanged;

  const UserRolesTab({
    super.key,
    required this.userId,
    required this.canEdit,
    required this.roleLabel,
    required this.l10n,
    this.onCountChanged,
  });

  @override
  State<UserRolesTab> createState() => _UserRolesTabState();
}

class _UserRolesTabState extends State<UserRolesTab> {
  List<dynamic> _roles = [];
  List<String> _availableRoles = ['admin', 'organizer', 'user', 'jury'];

  AppLocalizations get l10n => widget.l10n;

  @override
  void initState() {
    super.initState();
    _loadRoles();
    _loadAvailableRoles();
  }

  void _publishCount() => widget.onCountChanged?.call(_roles.length);

  Future<void> _loadRoles() async {
    try {
      dynamic data;
      try {
        data = await (ApiService() as dynamic).getUserRoles(widget.userId);
      } catch (_) {
        data = await ApiService().request('GET', '/users/${widget.userId}/roles/');
      }
      final items = data is List ? data : (data is Map && data['items'] is List ? data['items'] as List : <dynamic>[]);
      if (mounted) {
        setState(() => _roles = items);
        _publishCount();
      }
    } catch (_) {}
  }

  Future<void> _loadAvailableRoles() async {
    try {
      final data = await ApiService().request('GET', '/roles/');
      final items = data is List ? data : (data is Map && data['items'] is List ? data['items'] as List : <dynamic>[]);
      if (items.isNotEmpty && mounted) {
        setState(() {
          _availableRoles = items.map((e) {
            if (e is Map) {
              final d = (e['display_name'] ?? e['displayName'] ?? e['name'])?.toString();
              return d ?? 'user';
            }
            return e.toString();
          }).toList();
        });
      }
    } catch (_) {}
  }

  Future<void> _addRole() async {
    final selected = await showDialog<String>(
      context: context,
      builder: (_) => RolePickerDialog(roles: _availableRoles, l10n: l10n),
    );
    if (selected == null) return;
    try {
      await ApiService().updateUser(widget.userId, {'role': selected});
    } catch (_) {}
    try {
      await ApiService().request('POST', '/users/${widget.userId}/roles/', body: json.encode({'role': selected}));
    } catch (_) {}
    await _loadRoles();
    if (mounted) showAppSnack(context, l10n.profileUpdated);
  }

  Future<void> _removeRole(dynamic r) async {
    try {
      int? roleId;
      if (r is Map) {
        roleId = r['id'] is int ? r['id'] as int : int.tryParse('${r['id'] ?? ''}');
      }
      if (roleId != null) {
        await ApiService().request('DELETE', '/users/${widget.userId}/roles/$roleId');
      } else {
        await ApiService().request(
          'DELETE',
          '/users/${widget.userId}/roles/',
          body: json.encode({'role': r.toString()}),
        );
      }
      await _loadRoles();
    } catch (e) {
      debugPrint('Error: $e');
      if (mounted) showAppSnack(context, l10n.loadError);
    }
  }

  @override
  Widget build(BuildContext context) {
    final theme = Theme.of(context);
    final colorScheme = theme.colorScheme;
    return Column(
      crossAxisAlignment: CrossAxisAlignment.start,
      children: [
        Wrap(
          spacing: 8,
          runSpacing: 8,
          children: [
            for (final r in _roles)
              Chip(
                label: Text(widget.roleLabel(r)),
                deleteIcon: widget.canEdit ? const Icon(Icons.close, size: 18) : null,
                onDeleted: widget.canEdit ? () => _removeRole(r) : null,
              ),
            if (_roles.isEmpty)
              Text(l10n.profileNoRoles,
                  style: theme.textTheme.bodyMedium?.copyWith(color: colorScheme.onSurfaceVariant)),
          ],
        ),
        if (widget.canEdit) ...[
          const SizedBox(height: 16),
          OutlinedButton.icon(icon: const Icon(Icons.add), label: Text(l10n.profileAddRole), onPressed: _addRole),
        ],
      ],
    );
  }
}
