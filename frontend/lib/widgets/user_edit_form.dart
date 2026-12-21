import 'package:material_ui/material_ui.dart';

import '../l10n/app_localizations.dart';
import '../models/user_model.dart';
import 'reusable_widgets.dart';

/// Formulario de edición de perfil de usuario.
///
/// Es dueño de sus controladores y del estado del formulario; la pantalla solo
/// obtiene el payload validado con [UserEditFormState.buildPayload].
class UserEditForm extends StatefulWidget {
  final User user;
  final AppLocalizations l10n;
  final VoidCallback onSubmit;

  const UserEditForm({
    super.key,
    required this.user,
    required this.l10n,
    required this.onSubmit,
  });

  @override
  UserEditFormState createState() => UserEditFormState();
}

class UserEditFormState extends State<UserEditForm> {
  final _formKey = GlobalKey<FormState>();
  late final TextEditingController _fullNameController;
  late final TextEditingController _bioController;
  late final TextEditingController _emailController;
  late final TextEditingController _taglineController;
  late final TextEditingController _bannerController;
  late final TextEditingController _avatarController;
  late final TextEditingController _websiteController;
  late final TextEditingController _instagramController;
  late final TextEditingController _xController;
  late final TextEditingController _youtubeController;
  late bool _isPublic;
  late bool _isPublicEmail;
  late bool _isPublicBio;
  late bool _isPublicLocation;

  AppLocalizations get l10n => widget.l10n;

  @override
  void initState() {
    super.initState();
    final u = widget.user;
    final social = userSocialLinks(u);
    _fullNameController = TextEditingController(text: u.fullName ?? '');
    _bioController = TextEditingController(text: u.bio ?? '');
    _emailController = TextEditingController(text: u.email ?? '');
    _taglineController = TextEditingController(text: userTagline(u));
    _bannerController = TextEditingController(text: userBannerUrl(u));
    _avatarController = TextEditingController(text: u.avatarUrl ?? '');
    _websiteController = TextEditingController(text: social['website'] ?? '');
    _instagramController = TextEditingController(text: social['instagram'] ?? '');
    _xController = TextEditingController(text: social['x'] ?? social['twitter'] ?? '');
    _youtubeController = TextEditingController(text: social['youtube'] ?? '');
    _isPublic = u.isPublic;
    _isPublicEmail = u.isPublicEmail;
    _isPublicBio = u.isPublicBio;
    _isPublicLocation = u.isPublicLocation;
  }

  @override
  void dispose() {
    for (final c in [
      _fullNameController,
      _bioController,
      _emailController,
      _taglineController,
      _bannerController,
      _avatarController,
      _websiteController,
      _instagramController,
      _xController,
      _youtubeController,
    ]) {
      c.dispose();
    }
    super.dispose();
  }

  Map<String, String> _socialLinksPayload() {
    final m = <String, String>{};
    if (_websiteController.text.trim().isNotEmpty) m['website'] = _websiteController.text.trim();
    if (_instagramController.text.trim().isNotEmpty) m['instagram'] = _instagramController.text.trim();
    if (_xController.text.trim().isNotEmpty) m['x'] = _xController.text.trim();
    if (_youtubeController.text.trim().isNotEmpty) m['youtube'] = _youtubeController.text.trim();
    return m;
  }

  /// Valida el formulario y devuelve el payload para la API, o null si no es válido.
  Map<String, dynamic>? buildPayload() {
    if (!(_formKey.currentState?.validate() ?? false)) return null;
    return {
      'full_name': _fullNameController.text.isNotEmpty ? _fullNameController.text.trim() : null,
      if (_emailController.text.trim().isNotEmpty) 'email': _emailController.text.trim(),
      'bio': _bioController.text.isNotEmpty ? _bioController.text.trim() : null,
      'avatar_url': _avatarController.text.trim().isNotEmpty ? _avatarController.text.trim() : null,
      'banner_url': _bannerController.text.trim().isNotEmpty ? _bannerController.text.trim() : null,
      'tagline': _taglineController.text.trim().isNotEmpty ? _taglineController.text.trim() : null,
      'social_links': _socialLinksPayload(),
      'is_public': _isPublic,
      'is_public_email': _isPublicEmail,
      'is_public_bio': _isPublicBio,
      'is_public_location': _isPublicLocation,
    };
  }

  @override
  Widget build(BuildContext context) {
    return Form(
      key: _formKey,
      autovalidateMode: AutovalidateMode.onUserInteraction,
      child: Column(
        crossAxisAlignment: CrossAxisAlignment.stretch,
        children: [
          SemanticTextField(controller: _fullNameController, label: l10n.fullName, semanticLabel: l10n.fullName, helperText: l10n.fullName, textInputAction: TextInputAction.next),
          const SizedBox(height: 16),
          SemanticTextField(controller: _emailController, label: l10n.email, semanticLabel: l10n.email, helperText: l10n.email, keyboardType: TextInputType.emailAddress, textInputAction: TextInputAction.next),
          const SizedBox(height: 16),
          SemanticTextField(controller: _bioController, label: l10n.bio, semanticLabel: l10n.bio, helperText: l10n.bioLengthHint(500), maxLines: 3, maxLength: 500, textInputAction: TextInputAction.next),
          const SizedBox(height: 16),
          SemanticTextField(controller: _taglineController, label: l10n.profileTagline, semanticLabel: l10n.profileTagline, helperText: l10n.profileTagline, textInputAction: TextInputAction.next, maxLength: 120),
          const SizedBox(height: 16),
          SemanticTextField(controller: _avatarController, label: l10n.profileAvatarUrl, semanticLabel: l10n.profileAvatarUrl, helperText: l10n.profileAvatarUrl, keyboardType: TextInputType.url, textInputAction: TextInputAction.next),
          const SizedBox(height: 16),
          SemanticTextField(controller: _bannerController, label: l10n.profileCoverUrl, semanticLabel: l10n.profileCoverUrl, helperText: l10n.profileCoverUrl, keyboardType: TextInputType.url, textInputAction: TextInputAction.next),
          const SizedBox(height: 16),
          SemanticTextField(controller: _websiteController, label: l10n.profileWeb, semanticLabel: l10n.profileWeb, helperText: l10n.profileWeb, keyboardType: TextInputType.url, textInputAction: TextInputAction.next),
          const SizedBox(height: 16),
          SemanticTextField(controller: _instagramController, label: l10n.profileInstagram, semanticLabel: l10n.profileInstagram, helperText: l10n.profileInstagram, textInputAction: TextInputAction.next),
          const SizedBox(height: 16),
          SemanticTextField(controller: _xController, label: l10n.profileX, semanticLabel: l10n.profileX, helperText: l10n.profileX, textInputAction: TextInputAction.next),
          const SizedBox(height: 16),
          SemanticTextField(controller: _youtubeController, label: l10n.profileYouTube, semanticLabel: l10n.profileYouTube, helperText: l10n.profileYouTube, textInputAction: TextInputAction.next, onSubmitted: (_) => widget.onSubmit()),
          const Divider(height: 32),
          SwitchListTile(title: Text(l10n.publicProfile), subtitle: Text(_isPublic ? l10n.visibleToAll : l10n.onlyVisibleToYou), value: _isPublic, onChanged: (v) => setState(() => _isPublic = v), secondary: Icon(_isPublic ? Icons.public : Icons.lock), contentPadding: EdgeInsets.zero),
          SwitchListTile(title: Text(l10n.showEmail), subtitle: Text(_isPublicEmail ? l10n.visibleToAll : l10n.onlyVisibleToYou), value: _isPublicEmail, onChanged: (v) => setState(() => _isPublicEmail = v), secondary: Icon(_isPublicEmail ? Icons.email : Icons.email_outlined), contentPadding: EdgeInsets.zero),
          SwitchListTile(title: Text(l10n.showBio), subtitle: Text(_isPublicBio ? l10n.visibleToAll : l10n.onlyVisibleToYou), value: _isPublicBio, onChanged: (v) => setState(() => _isPublicBio = v), secondary: Icon(_isPublicBio ? Icons.description : Icons.description_outlined), contentPadding: EdgeInsets.zero),
          SwitchListTile(title: Text(l10n.showLocation), subtitle: Text(_isPublicLocation ? l10n.visibleToAll : l10n.onlyVisibleToYou), value: _isPublicLocation, onChanged: (v) => setState(() => _isPublicLocation = v), secondary: Icon(_isPublicLocation ? Icons.location_on : Icons.location_off), contentPadding: EdgeInsets.zero),
        ],
      ),
    );
  }
}

/// Tagline pública del usuario (campo dinámico del modelo).
String userTagline(User u) {
  try {
    return (u as dynamic).tagline as String? ?? '';
  } catch (_) {
    return '';
  }
}

/// Banner del usuario (campo dinámico del modelo).
String userBannerUrl(User u) {
  try {
    return (u as dynamic).bannerUrl as String? ?? '';
  } catch (_) {
    return '';
  }
}

/// Redes sociales del usuario normalizadas a un mapa.
Map<String, String> userSocialLinks(User u) {
  final social = <String, String>{};
  try {
    final s = (u as dynamic).socialLinks;
    if (s is Map) {
      for (final e in s.entries) {
        social[e.key.toString()] = e.value.toString();
      }
    }
  } catch (_) {}
  return social;
}
