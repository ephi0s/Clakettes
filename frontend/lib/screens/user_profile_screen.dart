import 'dart:convert';
import 'package:material_ui/material_ui.dart';
import 'package:flutter/services.dart';
import '../l10n/app_localizations.dart';
import '../models/user_model.dart';
import '../services/api_service.dart';
import '../widgets/reusable_widgets.dart';
import '../widgets/palmares_tab.dart';
import '../widgets/participant_tags_tab.dart';
import '../widgets/user_edit_form.dart';
import '../widgets/user_aliases_section.dart';
import '../widgets/message_composer_dialog.dart';
import '../widgets/profile_identity_section.dart';
import '../widgets/user_roles_tab.dart';
import '../widgets/privacy_settings_card.dart';
import '../widgets/profile_account_section.dart';
import '../widgets/profile_cover_header.dart';
import '../widgets/profile_location_map.dart';
import '../widgets/confirm_dialog.dart';
import '../widgets/language_picker.dart';
import '../services/auth_service.dart';
import '../services/chat_backend/chat_service.dart';
import '../services/session_cleanup_service.dart';
import '../widgets/open_in_maps_action.dart';
import '../widgets/publication_panel.dart';
import '../main_scaffold.dart';

class UserProfileScreen extends StatefulWidget {
  final User user;
  final User? currentUser;

  const UserProfileScreen({super.key, required this.user, this.currentUser});

  @override
  State<UserProfileScreen> createState() => _UserProfileScreenState();
}

class _UserProfileScreenState extends State<UserProfileScreen> {
  late User _user;
  Map<String, String> _socialLinks = {};
  final _editFormKey = GlobalKey<UserEditFormState>();
  bool _isEditing = false;
  bool _isSaving = false;
  late bool _isPublic;
  late bool _isPublicEmail;
  late bool _isPublicBio;
  late bool _isPublicLocation;
  late AppLocalizations l10n;
  bool _isFollowing = false;
  bool _followLoading = false;

  User? _fetchedCurrentUser;
  int _rolesCount = 0;
  int _palmaresCount = 0;
  int _aliasesCount = 0;

  bool get _isOwnProfile => (_fetchedCurrentUser ?? widget.currentUser)?.id == _user.id;
  bool get _canEdit {
    final cu = _fetchedCurrentUser ?? widget.currentUser;
    if (cu == null) return false;
    if (_isOwnProfile) return true;
    if (cu.role == 'admin') return true;
    if (cu.role == 'organizer') return true;
    return false;
  }
  bool get _canDelete {
    final cu = _fetchedCurrentUser ?? widget.currentUser;
    if (cu == null) return false;
    final role = cu.role;
    if (role == 'admin') return true;
    if (role == 'organizer') return true;
    return false;
  }
  bool get _canModerateWall {
    final cu = _fetchedCurrentUser ?? widget.currentUser;
    if (cu == null) return false;
    if (_isOwnProfile) return true;
    if (cu.role == 'admin') return true;
    return false;
  }
  bool get _isAdmin => (_fetchedCurrentUser ?? widget.currentUser)?.role == 'admin';
  bool get _canManageTags {
    final cu = _fetchedCurrentUser ?? widget.currentUser;
    if (cu == null) return false;
    return cu.role == 'admin' || cu.role == 'organizer';
  }

  String get _bannerUrl => userBannerUrl(_user);

  String get _tagline => userTagline(_user);

  @override
  void initState() {
    super.initState();
    _user = widget.user;
    _socialLinks = userSocialLinks(_user);
    _isPublic = _user.isPublic;
    _isPublicEmail = _user.isPublicEmail;
    _isPublicBio = _user.isPublicBio;
    _isPublicLocation = _user.isPublicLocation;
    _loadCurrentUserIfNeeded();
    _loadFollowStatus();
  }

  @override
  void didChangeDependencies() {
    super.didChangeDependencies();
    l10n = AppLocalizations.of(context)!;
  }

  Future<void> _openInMaps(double lat, double lng, String label) =>
      openInMaps(lat, lng, label: label);

  Future<void> _saveProfile() async {
    final payload = _editFormKey.currentState?.buildPayload();
    if (payload == null) return;
    setState(() => _isSaving = true);
    try {
      final updated = await ApiService().updateUser(_user.id!, payload);
      if (mounted) {
        setState(() {
          _user = updated;
          _socialLinks = Map<String, String>.from(payload['social_links'] as Map);
          _isPublic = payload['is_public'] as bool;
          _isPublicEmail = payload['is_public_email'] as bool;
          _isPublicBio = payload['is_public_bio'] as bool;
          _isPublicLocation = payload['is_public_location'] as bool;
          _isEditing = false;
        });
        showAppSnack(context, l10n.profileUpdated);
      }
    } catch (e) {
      debugPrint('Error: $e');
      if (mounted) {
        showAppSnack(context, l10n.loadError);
      }
    } finally {
      if (mounted) setState(() => _isSaving = false);
    }
  }

  Future<void> _deleteUser() async {
    final confirmed = await showConfirmDialog(context, title: l10n.delete, message: l10n.confirmDelete);
    if (!confirmed) return;
    try {
      await ApiService().deleteUser(_user.id!);
      if (mounted) Navigator.pop(context, true);
    } catch (e) {
      debugPrint('Error: $e');
      if (mounted) {
        showAppSnack(context, l10n.loadError);
      }
    }
  }

  Future<void> _loadCurrentUserIfNeeded() async {
    if (widget.currentUser == null) {
      final user = await AuthService().getCurrentUser();
      if (mounted) setState(() => _fetchedCurrentUser = user);
    }
  }

  String _roleLabel(dynamic r) {
    if (r is Map) {
      final raw = (r['role'] ?? r['name'] ?? r['display_name'] ?? r['displayName'] ?? '').toString();
      try {
        return l10n.getRoleTranslation(raw);
      } catch (_) {
        return raw.isNotEmpty ? raw : r.toString();
      }
    }
    try {
      return l10n.getRoleTranslation(r.toString());
    } catch (_) {
      return r.toString();
    }
  }

  Future<void> _exportMyData() async {
    try {
      final data = await ApiService().exportMyData();
      final jsonStr = const JsonEncoder.withIndent('  ').convert(data);
      if (!mounted) return;
      await showDialog(
        context: context,
        builder: (ctx) => AlertDialog(
          title: Text(l10n.translate('exportDataTitle')),
          content: SizedBox(
            width: 500,
            height: 400,
            child: SingleChildScrollView(child: SelectableText(jsonStr, style: const TextStyle(fontFamily: 'monospace', fontSize: 12))),
          ),
          actions: [
            TextButton(
              onPressed: () {
                Clipboard.setData(ClipboardData(text: jsonStr));
                Navigator.pop(ctx);
                showAppSnack(context, l10n.translate('copiedToClipboard'));
              },
              child: Text(l10n.translate('copy')),
            ),
            TextButton(onPressed: () => Navigator.pop(ctx), child: Text(l10n.close)),
          ],
        ),
      );
    } catch (e) {
      debugPrint('Error: $e');
      if (mounted) {
        showAppSnack(context, l10n.translate('exportDataFailed'));
      }
    }
  }

  Future<void> _deleteMyAccount() async {
    final confirmed = await showConfirmDialog(context, title: l10n.translate('deleteAccountTitle'), message: l10n.translate('deleteAccountConfirm'));
    if (!confirmed) return;
    try {
      await ApiService().deleteMyAccount();
      await SessionCleanupService.logout();
      if (mounted) {
        Navigator.pushAndRemoveUntil(context, MaterialPageRoute(builder: (_) => const MainScaffold()), (_) => false);
      }
    } catch (e) {
      debugPrint('Error: $e');
      if (mounted) {
        showAppSnack(context, l10n.translate('deleteAccountFailed'));
      }
    }
  }

  void _showLanguagePicker() {
    showLanguagePicker(context);
  }

  Future<void> _loadFollowStatus() async {
    final id = _user.id;
    if (id == null) return;
    try {
      final data = await ApiService().getFollowStatus(id);
      if (mounted) setState(() => _isFollowing = data['is_following'] == true);
    } catch (_) {}
  }

  Future<void> _toggleFollow() async {
    final id = _user.id;
    if (id == null || _followLoading || _isOwnProfile) return;
    setState(() => _followLoading = true);
    try {
      if (_isFollowing) {
        await ApiService().unfollowUser(id);
      } else {
        await ApiService().followUser(id);
      }
      await _loadFollowStatus();
    } catch (e) {
      debugPrint('Error: $e');
      if (mounted) {
        showAppSnack(context, l10n.loadError);
      }
    } finally {
      if (mounted) setState(() => _followLoading = false);
    }
  }

  Future<void> _openMessage() async {
    final recipientId = _user.id;
    if (recipientId == null) return;
    User? me = _fetchedCurrentUser ?? widget.currentUser;
    if (me == null) {
      try {
        me = await AuthService().getCurrentUser();
      } catch (_) {}
    }
    if (me?.id == null) {
      if (mounted) {
        showAppSnack(context, l10n.loadError);
      }
      return;
    }
    if (!mounted) return;
    final content = await showDialog<String>(
      context: context,
      builder: (_) => MessageComposerDialog(l10n: l10n),
    );
    if (content == null || content.isEmpty) return;
    final chat = ChatService(api: ApiService(), auth: AuthService());
    try {
      await chat.sendMessage(senderId: me!.id!, content: content, receiverId: recipientId);
      if (mounted) {
        showAppSnack(context, l10n.requestSent);
      }
    } catch (e) {
      debugPrint('Error: $e');
      if (mounted) {
        showAppSnack(context, l10n.loadError);
      }
    } finally {
      await chat.dispose();
    }
  }

  void _editBanner() {
    if (!_canEdit) return;
    setState(() => _isEditing = true);
  }

  @override
  Widget build(BuildContext context) {
    final theme = Theme.of(context);
    final colorScheme = theme.colorScheme;
    final user = _user;
    l10n = AppLocalizations.of(context)!;
    return Scaffold(
      appBar: AppBar(
        title: SemanticHeader(text: l10n.userProfile),
        actions: [
          if (_isEditing)
            Semantics(
              label: l10n.save,
              child: Tooltip(
                message: l10n.save,
                child: IconButton(
                  icon: _isSaving
                      ? const SizedBox(height: 20, width: 20, child: CircularProgressIndicator(strokeWidth: 2))
                      : const Icon(Icons.save),
                  onPressed: _isSaving ? null : () { _saveProfile(); },
                ),
              ),
            )
          else if (_canEdit) ...[
            if (_canDelete)
              Semantics(
                label: l10n.delete,
                child: Tooltip(
                  message: l10n.delete,
                  child: IconButton(icon: const Icon(Icons.delete_outline), onPressed: _deleteUser),
                ),
              ),
            Semantics(
              label: l10n.edit,
              child: Tooltip(
                message: l10n.edit,
                child: IconButton(icon: const Icon(Icons.edit), onPressed: () => setState(() => _isEditing = true)),
              ),
            ),
          ],
        ],
      ),
      body: _isEditing
          ? SingleChildScrollView(
              padding: const EdgeInsets.all(24),
              child: Center(
                child: ConstrainedBox(
                  constraints: const BoxConstraints(maxWidth: 600),
                  child: UserEditForm(
                    key: _editFormKey,
                    user: _user,
                    l10n: l10n,
                    onSubmit: _saveProfile,
                  ),
                ),
              ),
            )
          : DefaultTabController(
              length: 5,
              child: NestedScrollView(
                headerSliverBuilder: (ctx, inner) => [
                  SliverToBoxAdapter(
                    child: ProfileCoverHeader(
                      user: user,
                      banner: _bannerUrl,
                      canEdit: _canEdit,
                      tagline: _tagline,
                      socialLinks: _socialLinks,
                      palmaresCount: _palmaresCount,
                      rolesCount: _rolesCount,
                      aliasesCount: _aliasesCount,
                      isOwnProfile: _isOwnProfile,
                      isFollowing: _isFollowing,
                      followLoading: _followLoading,
                      onEditBanner: _editBanner,
                      onToggleFollow: _toggleFollow,
                      onOpenMessage: _openMessage,
                      onEditProfile: () => setState(() => _isEditing = true),
                      l10n: l10n,
                    ),
                  ),
                ],
                body: Column(
                  children: [
                    TabBar(tabs: [Tab(text: l10n.bio), Tab(text: l10n.profileAchievements), Tab(text: l10n.rolesTitle), Tab(text: l10n.profilePublications), Tab(text: l10n.participantTags)]),
                    Expanded(
                      child: TabBarView(
                        children: [
                          SingleChildScrollView(padding: const EdgeInsets.all(24), child: _buildInfoTab(user, theme, colorScheme)),
                          SingleChildScrollView(
                            padding: const EdgeInsets.all(24),
                            child: PalmaresTab(
                              userId: user.id ?? 0,
                              l10n: l10n,
                              onCountChanged: (n) {
                                if (mounted) setState(() => _palmaresCount = n);
                              },
                            ),
                          ),
                          SingleChildScrollView(
                            padding: const EdgeInsets.all(24),
                            child: UserRolesTab(
                              userId: user.id ?? 0,
                              canEdit: _canEdit,
                              roleLabel: _roleLabel,
                              onCountChanged: (n) {
                                if (mounted) setState(() => _rolesCount = n);
                              },
                              l10n: l10n,
                            ),
                          ),
                          SingleChildScrollView(
                            padding: const EdgeInsets.all(24),
                            child: PublicationPanel(
                              scopeUserId: user.id,
                              canModerate: _canModerateWall,
                              currentUserId: (_fetchedCurrentUser ?? widget.currentUser)?.id,
                            ),
                          ),
                          SingleChildScrollView(
                            padding: const EdgeInsets.all(24),
                            child: user.id == null
                                ? Text(l10n.noParticipantTags)
                                : ParticipantTagsTab(
                                    userId: user.id!,
                                    isOwnProfile: _isOwnProfile,
                                    canManageTags: _canManageTags,
                                    l10n: l10n,
                                  ),
                          ),
                        ],
                      ),
                    ),
                  ],
                ),
              ),
            ),
    );
  }


  Widget _buildInfoTab(User user, ThemeData theme, ColorScheme colorScheme) {
    return Center(
      child: ConstrainedBox(
        constraints: const BoxConstraints(maxWidth: 800),
        child: Column(
          crossAxisAlignment: CrossAxisAlignment.start,
          children: [
            ProfileIdentitySection(
              user: user,
              canModerateWall: _canModerateWall,
              isAdmin: _isAdmin,
              roleLabel: _roleLabel,
              l10n: l10n,
            ),
            const SizedBox(height: 24),
            PrivacySettingsCard(
              user: user,
              isPublic: _isPublic,
              isPublicEmail: _isPublicEmail,
              isPublicBio: _isPublicBio,
              isPublicLocation: _isPublicLocation,
              isEditing: _isEditing,
              onPublicChanged: (v) => setState(() => _isPublic = v),
              onEmailChanged: (v) => setState(() => _isPublicEmail = v),
              onBioChanged: (v) => setState(() => _isPublicBio = v),
              onLocationChanged: (v) => setState(() => _isPublicLocation = v),
              onLanguageTap: _showLanguagePicker,
              l10n: l10n,
            ),
            if (_isOwnProfile) ...[
              const SizedBox(height: 24),
              ProfileAccountSection(
                onExport: _exportMyData,
                onDelete: _deleteMyAccount,
                l10n: l10n,
              ),
            ],
            if (user.latitude != null && user.longitude != null) ...[
              const SizedBox(height: 24),
              ProfileLocationMap(
                latitude: user.latitude!,
                longitude: user.longitude!,
                label: user.fullName ?? user.username,
                onOpenInMaps: _openInMaps,
                openLabel: l10n.openInMaps,
              ),
            ],
            const SizedBox(height: 24),
            if (user.id != null)
              UserAliasesSection(
                userId: user.id!,
                canEdit: _canEdit,
                l10n: l10n,
                onCountChanged: (n) {
                  if (mounted) setState(() => _aliasesCount = n);
                },
              ),
          ],
        ),
      ),
    );
  }

}
