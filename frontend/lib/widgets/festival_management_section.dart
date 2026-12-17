import 'package:material_ui/material_ui.dart';

import '../l10n/app_localizations.dart';
import '../models/festival_model.dart';
import '../screens/awards_screen.dart';
import '../screens/committees_screen.dart';
import '../screens/events_management_screen.dart';
import '../screens/member_directory_screen.dart';
import '../screens/registration_forms_screen.dart';
import '../screens/shortfilms_screen.dart';
import 'reusable_widgets.dart';

/// Accesos de gestión del festival para usuarios autenticados.
class FestivalManagementSection extends StatelessWidget {
  final Festival festival;
  final VoidCallback onOpenRulebooks;
  final AppLocalizations l10n;

  const FestivalManagementSection({
    super.key,
    required this.festival,
    required this.onOpenRulebooks,
    required this.l10n,
  });

  @override
  Widget build(BuildContext context) {
    final theme = Theme.of(context);
    final colorScheme = theme.colorScheme;
    final f = festival;
    return Container(
      padding: const EdgeInsets.all(16),
      decoration: BoxDecoration(
        color: colorScheme.surfaceContainerLow,
        borderRadius: BorderRadius.circular(12),
      ),
      child: Column(
        crossAxisAlignment: CrossAxisAlignment.start,
        children: [
          SemanticHeader(text: l10n.management, style: theme.textTheme.titleSmall?.copyWith(color: colorScheme.primary)),
          const SizedBox(height: 12),
          Wrap(spacing: 8, runSpacing: 8, children: [
            ActionChip(
              avatar: Icon(Icons.assignment_outlined, size: 18, color: colorScheme.primary),
              label: Text(l10n.registrationForms),
              onPressed: () => Navigator.push(context, MaterialPageRoute(builder: (_) => RegistrationFormsScreen(festivalId: f.id!, festivalName: f.name))),
            ),
            ActionChip(
              avatar: Icon(Icons.event, size: 18, color: colorScheme.secondary),
              label: Text(l10n.events),
              onPressed: () => Navigator.push(context, MaterialPageRoute(builder: (_) => EventsManagementScreen(festivalId: f.id!, festivalName: f.name))),
            ),
            ActionChip(
              avatar: Icon(Icons.groups, size: 18, color: colorScheme.tertiary),
              label: Text(l10n.committees),
              onPressed: () => Navigator.push(context, MaterialPageRoute(builder: (_) => CommitteesScreen(festivalId: f.id!, festivalName: f.name))),
            ),
            ActionChip(
              avatar: Icon(Icons.emoji_events, size: 18, color: colorScheme.primary),
              label: Text(l10n.awards),
              onPressed: () => Navigator.push(context, MaterialPageRoute(builder: (_) => AwardsScreen(festivalId: f.id!, festivalName: f.name))),
            ),
            ActionChip(
              avatar: Icon(Icons.description_outlined, size: 18, color: colorScheme.secondary),
              label: Text(l10n.rulebooks),
              onPressed: onOpenRulebooks,
            ),
            ActionChip(
              avatar: Icon(Icons.people, size: 18, color: colorScheme.secondary),
              label: Text(l10n.members),
              onPressed: () => Navigator.push(context, MaterialPageRoute(builder: (_) => MemberDirectoryScreen(festivalId: f.id, festivalName: f.name))),
            ),
            ActionChip(
              avatar: Icon(Icons.movie, size: 18, color: colorScheme.tertiary),
              label: Text('${l10n.shortFilms} (${f.shortfilmCount})'),
              onPressed: () => Navigator.push(context, MaterialPageRoute(builder: (_) => ShortFilmsScreen(festivalId: f.id!, festivalName: f.name))),
            ),
          ]),
        ],
      ),
    );
  }
}
