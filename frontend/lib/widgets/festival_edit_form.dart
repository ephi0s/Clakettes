import 'package:image_picker/image_picker.dart';
import 'package:material_ui/material_ui.dart';

import '../l10n/app_localizations.dart';
import '../models/festival_model.dart';
import '../services/api_service.dart';
import 'festival_images_editor.dart';
import 'festival_social_fields.dart';
import 'reusable_widgets.dart';

/// Formulario de edición de un festival.
///
/// Es dueño de sus controladores y del estado del formulario; la pantalla solo
/// obtiene el payload validado con [FestivalEditFormState.buildPayload].
class FestivalEditForm extends StatefulWidget {
  final Festival festival;
  final List<String> images;
  final VoidCallback onAddImage;
  final ValueChanged<String> onRemoveImage;
  final AppLocalizations l10n;

  const FestivalEditForm({
    super.key,
    required this.festival,
    required this.images,
    required this.onAddImage,
    required this.onRemoveImage,
    required this.l10n,
  });

  @override
  FestivalEditFormState createState() => FestivalEditFormState();
}

class FestivalEditFormState extends State<FestivalEditForm> {
  final _formKey = GlobalKey<FormState>();
  late final TextEditingController _nameController;
  late final TextEditingController _descriptionController;
  late final TextEditingController _locationController;
  late final TextEditingController _latitudeController;
  late final TextEditingController _longitudeController;
  late final TextEditingController _websiteController;
  late final TextEditingController _logoUrlController;
  late final TextEditingController _bannerController;
  late final TextEditingController _taglineController;
  late final TextEditingController _socialWebsiteController;
  late final TextEditingController _instagramController;
  late final TextEditingController _xController;
  late final TextEditingController _youtubeController;
  late bool _isActive;

  AppLocalizations get l10n => widget.l10n;

  @override
  void initState() {
    super.initState();
    final f = widget.festival;
    _nameController = TextEditingController(text: f.name);
    _descriptionController = TextEditingController(text: f.description ?? '');
    _locationController = TextEditingController(text: f.location ?? '');
    _latitudeController = TextEditingController(text: f.latitude?.toString() ?? '');
    _longitudeController = TextEditingController(text: f.longitude?.toString() ?? '');
    _websiteController = TextEditingController(text: f.website ?? '');
    _logoUrlController = TextEditingController(text: f.logoUrl ?? '');
    final social = festivalSocialLinks(f);
    _bannerController = TextEditingController(text: festivalBannerUrl(f));
    _taglineController = TextEditingController(text: festivalTagline(f));
    _socialWebsiteController = TextEditingController(text: social['website'] ?? '');
    _instagramController = TextEditingController(text: social['instagram'] ?? '');
    _xController = TextEditingController(text: social['x'] ?? social['twitter'] ?? '');
    _youtubeController = TextEditingController(text: social['youtube'] ?? '');
    _isActive = f.isActive;
  }

  @override
  void dispose() {
    for (final c in [
      _nameController,
      _descriptionController,
      _locationController,
      _latitudeController,
      _longitudeController,
      _websiteController,
      _logoUrlController,
      _bannerController,
      _taglineController,
      _socialWebsiteController,
      _instagramController,
      _xController,
      _youtubeController,
    ]) {
      c.dispose();
    }
    super.dispose();
  }

  Future<void> _pickMedia({required bool isLogo}) async {
    final picked = await ImagePicker().pickImage(source: ImageSource.gallery, maxWidth: 1600);
    if (picked == null) return;
    try {
      final data = await ApiService().uploadFile('/uploads/thumbnail', picked, errorLabel: 'Festival image');
      final url = data['url']?.toString();
      if (url == null || url.isEmpty) return;
      if (!mounted) return;
      setState(() {
        if (isLogo) {
          _logoUrlController.text = url;
        } else {
          _bannerController.text = url;
        }
      });
    } catch (e) {
      if (mounted) showAppSnack(context, l10n.loadError);
    }
  }

  /// Valida el formulario y devuelve el payload para la API, o null si no es válido.
  Map<String, dynamic>? buildPayload() {
    if (!(_formKey.currentState?.validate() ?? false)) return null;
    final social = <String, String>{};
    if (_socialWebsiteController.text.trim().isNotEmpty) social['website'] = _socialWebsiteController.text.trim();
    if (_instagramController.text.trim().isNotEmpty) social['instagram'] = _instagramController.text.trim();
    if (_xController.text.trim().isNotEmpty) social['x'] = _xController.text.trim();
    if (_youtubeController.text.trim().isNotEmpty) social['youtube'] = _youtubeController.text.trim();
    return {
      'name': _nameController.text.trim(),
      'description': _descriptionController.text.isNotEmpty ? _descriptionController.text.trim() : null,
      'location': _locationController.text.isNotEmpty ? _locationController.text.trim() : null,
      'latitude': double.tryParse(_latitudeController.text),
      'longitude': double.tryParse(_longitudeController.text),
      'is_active': _isActive,
      'website': _websiteController.text.isNotEmpty ? _websiteController.text.trim() : null,
      'logo_url': _logoUrlController.text.isNotEmpty ? _logoUrlController.text.trim() : null,
      'banner_url': _bannerController.text.trim().isNotEmpty ? _bannerController.text.trim() : null,
      'tagline': _taglineController.text.trim().isNotEmpty ? _taglineController.text.trim() : null,
      'social_links': social,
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
          SemanticTextField(
            controller: _nameController,
            label: l10n.name,
            semanticLabel: l10n.name,
            prefixIcon: const Icon(Icons.festival),
            textInputAction: TextInputAction.next,
            maxLength: 100,
            validator: (v) {
              if (v == null || v.trim().isEmpty) return l10n.getValidationMessage('required');
              return null;
            },
          ),
          const SizedBox(height: 16),
          SemanticTextField(
            controller: _descriptionController,
            label: l10n.description,
            semanticLabel: l10n.description,
            helperText: l10n.optional,
            prefixIcon: const Icon(Icons.description),
            maxLines: 3,
            maxLength: 500,
            textInputAction: TextInputAction.next,
          ),
          const SizedBox(height: 16),
          SemanticTextField(
            controller: _locationController,
            label: l10n.location,
            semanticLabel: l10n.location,
            helperText: l10n.optional,
            prefixIcon: const Icon(Icons.location_on),
            textInputAction: TextInputAction.next,
            maxLength: 100,
          ),
          const SizedBox(height: 16),
          Row(
            children: [
              Expanded(
                child: SemanticTextField(
                  controller: _latitudeController,
                  label: l10n.latitude,
                  semanticLabel: l10n.latitude,
                  helperText: l10n.optional,
                  prefixIcon: const Icon(Icons.north),
                  keyboardType: TextInputType.number,
                  textInputAction: TextInputAction.next,
                ),
              ),
              const SizedBox(width: 16),
              Expanded(
                child: SemanticTextField(
                  controller: _longitudeController,
                  label: l10n.longitude,
                  semanticLabel: l10n.longitude,
                  helperText: l10n.optional,
                  prefixIcon: const Icon(Icons.east),
                  keyboardType: TextInputType.number,
                  textInputAction: TextInputAction.next,
                ),
              ),
            ],
          ),
          const SizedBox(height: 16),
          SemanticTextField(
            controller: _websiteController,
            label: l10n.website,
            semanticLabel: l10n.website,
            helperText: l10n.optional,
            prefixIcon: const Icon(Icons.link),
            keyboardType: TextInputType.url,
            textInputAction: TextInputAction.next,
            maxLength: 200,
          ),
          const SizedBox(height: 16),
          SemanticTextField(
            controller: _logoUrlController,
            label: l10n.logoUrl,
            semanticLabel: l10n.logoUrl,
            helperText: l10n.optional,
            prefixIcon: const Icon(Icons.image),
            keyboardType: TextInputType.url,
            textInputAction: TextInputAction.next,
            maxLength: 200,
          ),
          const SizedBox(height: 8),
          Align(
            alignment: Alignment.centerLeft,
            child: OutlinedButton.icon(
              onPressed: () => _pickMedia(isLogo: true),
              icon: const Icon(Icons.upload_rounded),
              label: Text(l10n.logoUrl),
            ),
          ),
          const SizedBox(height: 16),
          SemanticTextField(
            controller: _bannerController,
            label: l10n.profileCoverUrl,
            semanticLabel: l10n.profileCoverUrl,
            helperText: l10n.profileCoverUrl,
            prefixIcon: const Icon(Icons.panorama),
            keyboardType: TextInputType.url,
            textInputAction: TextInputAction.next,
            maxLength: 300,
          ),
          const SizedBox(height: 8),
          Align(
            alignment: Alignment.centerLeft,
            child: OutlinedButton.icon(
              onPressed: () => _pickMedia(isLogo: false),
              icon: const Icon(Icons.upload_rounded),
              label: Text(l10n.profileCoverUrl),
            ),
          ),
          const SizedBox(height: 16),
          SemanticTextField(
            controller: _taglineController,
            label: l10n.profileTagline,
            semanticLabel: l10n.profileTagline,
            helperText: l10n.profileTagline,
            prefixIcon: const Icon(Icons.short_text),
            textInputAction: TextInputAction.next,
            maxLength: 120,
          ),
          const SizedBox(height: 16),
          FestivalSocialFields(
            website: _socialWebsiteController,
            instagram: _instagramController,
            x: _xController,
            youtube: _youtubeController,
            l10n: l10n,
          ),
          const SizedBox(height: 24),
          FestivalImagesEditor(
            images: widget.images,
            onAdd: widget.onAddImage,
            onRemove: widget.onRemoveImage,
            l10n: l10n,
          ),
          const SizedBox(height: 16),
          Semantics(
            label: l10n.active,
            child: SwitchListTile(
              title: Text(l10n.active),
              subtitle: Text(_isActive ? l10n.active : l10n.inactive),
              value: _isActive,
              onChanged: (v) => setState(() => _isActive = v),
            ),
          ),
        ],
      ),
    );
  }
}

/// Tagline pública del festival (campo dinámico del modelo legado).
String festivalTagline(Festival f) {
  try {
    final t = (f as dynamic).tagline as String?;
    return t ?? '';
  } catch (_) {
    return '';
  }
}

/// Banner del festival (campo dinámico del modelo legado).
String festivalBannerUrl(Festival f) {
  try {
    final d = f as dynamic;
    final b = d.bannerUrl as String?;
    if (b != null && b.isNotEmpty) return b;
    return d.banner_url as String? ?? '';
  } catch (_) {
    return '';
  }
}

/// Redes sociales del festival normalizadas a un mapa.
Map<String, String> festivalSocialLinks(Festival f) {
  final social = <String, String>{};
  try {
    final d = f as dynamic;
    final s = d.socialLinks ?? d.social_links;
    if (s is Map) {
      for (final e in s.entries) {
        social[e.key.toString()] = e.value.toString();
      }
    }
  } catch (_) {}
  if (social['website'] == null && (f.website ?? '').isNotEmpty) {
    social['website'] = f.website!;
  }
  return social;
}
