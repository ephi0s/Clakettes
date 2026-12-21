import 'package:material_ui/material_ui.dart';

import '../l10n/app_localizations.dart';
import '../models/user_model.dart';
import 'badges_row.dart';
import 'reusable_widgets.dart';

/// Datos de identidad visibles de un perfil: insignias, email, rol y bio.
class ProfileIdentitySection extends StatelessWidget {
  final User user;
  final bool canModerateWall;
  final bool isAdmin;
  final String Function(String role) roleLabel;
  final AppLocalizations l10n;

  const ProfileIdentitySection({
    super.key,
    required this.user,
    required this.canModerateWall,
    required this.isAdmin,
    required this.roleLabel,
    required this.l10n,
  });

  @override
  Widget build(BuildContext context) {
    final theme = Theme.of(context);
    return Column(
      crossAxisAlignment: CrossAxisAlignment.start,
      children: [
        if (user.id != null) ProfileBadges(userId: user.id, canManage: canModerateWall, isAdmin: isAdmin),
        if (user.email != null)
          InfoRow(icon: Icons.email, semanticLabel: '${l10n.email}: ${user.email}', text: user.email!),
        if (user.role != null) ...[
          const SizedBox(height: 12),
          InfoRow(icon: Icons.badge, semanticLabel: '${l10n.role}: ${user.role}', text: roleLabel(user.role!)),
        ],
        if (user.bio != null) ...[
          const SizedBox(height: 24),
          SemanticHeader(text: l10n.bio, style: theme.textTheme.titleSmall?.copyWith(color: theme.colorScheme.primary)),
          const SizedBox(height: 8),
          Semantics(label: '${l10n.bio}: ${user.bio}', child: Text(user.bio!, style: theme.textTheme.bodyLarge)),
        ],
      ],
    );
  }
}
