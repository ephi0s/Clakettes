import 'package:material_ui/material_ui.dart';

import '../l10n/app_localizations.dart';
import '../main_scaffold.dart';
import '../models/session_model.dart';
import '../services/api_service.dart';
import '../services/session_cleanup_service.dart';
import 'confirm_dialog.dart';
import 'dav_subscription_section.dart';
import 'privacy_data_card.dart';
import 'reusable_widgets.dart';
import 'user_profile_cards.dart';

/// Sección de cuenta del perfil propio: sesiones, CalDAV y datos RGPD.
class ProfileAccountSection extends StatefulWidget {
  final VoidCallback onExport;
  final VoidCallback onDelete;
  final AppLocalizations l10n;

  const ProfileAccountSection({
    super.key,
    required this.onExport,
    required this.onDelete,
    required this.l10n,
  });

  @override
  State<ProfileAccountSection> createState() => _ProfileAccountSectionState();
}

class _ProfileAccountSectionState extends State<ProfileAccountSection> {
  List<UserSession> _sessions = [];
  bool _loading = true;

  AppLocalizations get l10n => widget.l10n;

  @override
  void initState() {
    super.initState();
    _loadSessions();
  }

  Future<void> _loadSessions() async {
    setState(() => _loading = true);
    try {
      final result = await ApiService().getSessions();
      if (mounted) {
        setState(() {
          _sessions = result.items;
          _loading = false;
        });
      }
    } catch (e) {
      debugPrint('Error: $e');
      if (mounted) setState(() => _loading = false);
    }
  }

  Future<void> _revokeSession(int sessionId) async {
    try {
      await ApiService().revokeSession(sessionId);
      if (mounted) showAppSnack(context, l10n.sessionRevoked);
      await _loadSessions();
    } on UnauthorizedException {
      if (mounted) showAppSnack(context, l10n.sessionRevoked);
    } catch (e) {
      if (mounted) showAppSnack(context, l10n.failedRevokeSession);
    }
  }

  Future<void> _revokeAllSessions() async {
    final confirmed = await showConfirmDialog(
      context,
      title: l10n.revokeAllSessionsTitle,
      message: l10n.revokeAllConfirm,
    );
    if (!confirmed) return;
    try {
      await ApiService().revokeAllSessions();
      await SessionCleanupService.logout();
      if (mounted) {
        showAppSnack(context, l10n.allSessionsRevoked);
        Navigator.pushAndRemoveUntil(context, MaterialPageRoute(builder: (_) => const MainScaffold()), (_) => false);
      }
    } catch (e) {
      debugPrint('Error: $e');
      if (mounted) showAppSnack(context, l10n.failedRevokeSessions);
    }
  }

  @override
  Widget build(BuildContext context) {
    return Column(
      crossAxisAlignment: CrossAxisAlignment.stretch,
      children: [
        SessionsCard(
          l10n: l10n,
          sessions: _sessions,
          loading: _loading,
          onRevokeAll: _revokeAllSessions,
          onRevoke: _revokeSession,
        ),
        const SizedBox(height: 24),
        const DavSubscriptionSection(),
        const SizedBox(height: 24),
        PrivacyDataCard(onExport: widget.onExport, onDelete: widget.onDelete, l10n: l10n),
      ],
    );
  }
}
