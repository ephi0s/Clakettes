import 'package:material_ui/material_ui.dart';

import '../l10n/app_localizations.dart';
import '../models/user_alias_model.dart';
import '../services/api_service.dart';
import 'confirm_dialog.dart';
import 'reusable_widgets.dart';
import 'user_alias_dialog.dart';
import 'user_profile_cards.dart';

/// Sección de alias de un usuario: carga sus datos y ejecuta las acciones.
class UserAliasesSection extends StatefulWidget {
  final int userId;
  final bool canEdit;
  final AppLocalizations l10n;
  final ValueChanged<int>? onCountChanged;

  const UserAliasesSection({
    super.key,
    required this.userId,
    required this.canEdit,
    required this.l10n,
    this.onCountChanged,
  });

  @override
  State<UserAliasesSection> createState() => _UserAliasesSectionState();
}

class _UserAliasesSectionState extends State<UserAliasesSection> {
  List<UserAlias> _aliases = [];
  bool _loading = true;

  AppLocalizations get l10n => widget.l10n;

  @override
  void initState() {
    super.initState();
    _load();
  }

  Future<void> _load() async {
    setState(() => _loading = true);
    try {
      final result = await ApiService().getUserAliases(widget.userId);
      if (mounted) {
        setState(() {
          _aliases = result.items;
          _loading = false;
        });
        widget.onCountChanged?.call(result.items.length);
      }
    } catch (e) {
      debugPrint('Error: $e');
      if (mounted) setState(() => _loading = false);
    }
  }

  Future<void> _showDialog({UserAlias? existing}) async {
    final data = await showDialog<Map<String, dynamic>>(
      context: context,
      builder: (_) => UserAliasDialog(existing: existing, l10n: l10n),
    );
    if (data == null) return;
    final aliasText = data['alias'] as String;
    final contextValue = data['context'] as String;
    final isPublic = data['is_public'] as bool;
    final visibility = data['visibility_scope'] as String;
    try {
      if (existing != null) {
        await ApiService().updateUserAlias(widget.userId, existing.id!, {
          'alias': aliasText,
          'context': contextValue,
          'is_public': isPublic,
          'visibility_scope': visibility,
        });
        if (mounted) showAppSnack(context, l10n.aliasUpdated);
      } else {
        await ApiService().createUserAlias(
          widget.userId,
          UserAlias(
            userId: widget.userId,
            alias: aliasText,
            context: contextValue,
            isPublic: isPublic,
            visibilityScope: visibility,
          ),
        );
        if (mounted) showAppSnack(context, l10n.aliasCreated);
      }
      await _load();
    } catch (e) {
      debugPrint('Error: $e');
      if (mounted) showAppSnack(context, l10n.loadError);
    }
  }

  Future<void> _delete(UserAlias alias) async {
    final confirmed = await showConfirmDialog(
      context,
      title: l10n.deleteAlias,
      message: '${l10n.confirmDeleteAlias} "${alias.alias}"?',
    );
    if (!confirmed) return;
    try {
      await ApiService().deleteUserAlias(widget.userId, alias.id!);
      await _load();
      if (mounted) showAppSnack(context, l10n.aliasDeleted);
    } catch (e) {
      debugPrint('Error: $e');
      if (mounted) showAppSnack(context, l10n.loadError);
    }
  }

  @override
  Widget build(BuildContext context) {
    return AliasesCard(
      l10n: l10n,
      aliases: _aliases,
      loading: _loading,
      canEdit: widget.canEdit,
      canAdd: widget.canEdit,
      onAdd: () => _showDialog(),
      onEdit: (a) => _showDialog(existing: a),
      onDelete: _delete,
    );
  }
}
