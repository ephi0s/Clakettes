import 'package:material_ui/material_ui.dart';

import '../l10n/app_localizations.dart';
import '../models/user_model.dart';
import '../screens/node_management_screen.dart';
import '../services/locale_service.dart';
import 'language_picker.dart';
import 'reusable_widgets.dart';

/// Modelo de item de navegación para la navegación responsive.
/// Usado por NavigationRail, NavigationBar y Drawer.
class NavItem {
  final IconData icon;
  final String label;
  final String semanticLabel;
  final int screenIndex;
  final int badge;

  const NavItem({
    required this.icon,
    required this.label,
    required this.semanticLabel,
    required this.screenIndex,
    this.badge = 0,
  });
}

/// Drawer de navegación con cabecera de perfil y accesos a idioma y nodos.
class AppDrawer extends StatelessWidget {
  final User? currentUser;
  final List<NavItem> navItems;
  final int selectedIndex;
  final ValueChanged<int> onNavigate;
  final AppLocalizations l10n;

  const AppDrawer({
    super.key,
    required this.currentUser,
    required this.navItems,
    required this.selectedIndex,
    required this.onNavigate,
    required this.l10n,
  });

  @override
  Widget build(BuildContext context) {
    final colorScheme = Theme.of(context).colorScheme;
    return Drawer(
      child: Column(
        children: [
          DrawerHeader(
            decoration: BoxDecoration(
              gradient: LinearGradient(
                begin: Alignment.topLeft,
                end: Alignment.bottomRight,
                colors: [
                  colorScheme.primary,
                  colorScheme.primary.withAlpha(180),
                ],
              ),
            ),
            child: SizedBox(
              width: double.infinity,
              child: Column(
                crossAxisAlignment: CrossAxisAlignment.start,
                mainAxisAlignment: MainAxisAlignment.end,
                children: [
                  ProfileAvatar(
                    imageUrl: currentUser?.avatarUrl,
                    fallbackText: currentUser?.username ?? '',
                    radius: 28,
                    backgroundColor: colorScheme.onPrimary.withAlpha(60),
                    foregroundColor: colorScheme.onPrimary,
                  ),
                  const SizedBox(height: 12),
                  Text(
                    currentUser?.fullName ?? currentUser?.username ?? l10n.appTitle,
                    style: Theme.of(context).textTheme.titleLarge?.copyWith(color: colorScheme.onPrimary, fontWeight: FontWeight.bold),
                  ),
                  if (currentUser?.role != null)
                    Text(
                      currentUser?.role ?? '',
                      style: Theme.of(context).textTheme.bodyMedium?.copyWith(color: colorScheme.onPrimary.withAlpha(180)),
                    ),
                ],
              ),
            ),
          ),
          Expanded(
            child: ListView(
              padding: EdgeInsets.zero,
              children: [
                for (final item in navItems)
                  ListTile(
                    leading: Icon(item.icon, size: 22),
                    title: Text(item.label, style: Theme.of(context).textTheme.bodyLarge),
                    selected: selectedIndex == item.screenIndex,
                    selectedTileColor: colorScheme.primaryContainer.withAlpha(80),
                    shape: RoundedRectangleBorder(borderRadius: BorderRadius.circular(12)),
                    onTap: () {
                      Navigator.pop(context);
                      onNavigate(item.screenIndex);
                    },
                  ),
                const Divider(),
                ListTile(
                  leading: const Icon(Icons.language, size: 22),
                  title: Text(l10n.language, style: Theme.of(context).textTheme.bodyLarge),
                  subtitle: Text(LocaleService.localeNames[
                      LocaleService.instance.currentLocale?.languageCode ?? 'en'] ?? 'English'),
                  shape: RoundedRectangleBorder(borderRadius: BorderRadius.circular(12)),
                  onTap: () => showLanguagePicker(context),
                ),
                const Divider(),
                ListTile(
                  leading: const Icon(Icons.hub, size: 22),
                  title: Text(l10n.nodeTitle, style: Theme.of(context).textTheme.bodyLarge),
                  subtitle: Text(l10n.backendFallbackSubtitle, style: const TextStyle(fontSize: 12)),
                  shape: RoundedRectangleBorder(borderRadius: BorderRadius.circular(12)),
                  onTap: () {
                    Navigator.pop(context);
                    Navigator.push(
                      context,
                      MaterialPageRoute(builder: (_) => const NodeManagementScreen()),
                    );
                  },
                ),
              ],
            ),
          ),
        ],
      ),
    );
  }
}
