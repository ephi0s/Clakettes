import 'package:material_ui/material_ui.dart';

import '../l10n/app_localizations.dart';
import 'reusable_widgets.dart';

/// Campos de edición de las redes sociales de un festival.
class FestivalSocialFields extends StatelessWidget {
  final TextEditingController website;
  final TextEditingController instagram;
  final TextEditingController x;
  final TextEditingController youtube;
  final AppLocalizations l10n;

  const FestivalSocialFields({
    super.key,
    required this.website,
    required this.instagram,
    required this.x,
    required this.youtube,
    required this.l10n,
  });

  @override
  Widget build(BuildContext context) {
    return Column(
      crossAxisAlignment: CrossAxisAlignment.stretch,
      children: [
        SemanticTextField(
          controller: website,
          label: l10n.profileWeb,
          semanticLabel: l10n.profileWeb,
          helperText: l10n.profileWeb,
          prefixIcon: const Icon(Icons.language),
          keyboardType: TextInputType.url,
          textInputAction: TextInputAction.next,
          maxLength: 200,
        ),
        const SizedBox(height: 16),
        SemanticTextField(
          controller: instagram,
          label: l10n.profileInstagram,
          semanticLabel: l10n.profileInstagram,
          helperText: l10n.profileInstagram,
          prefixIcon: const Icon(Icons.camera_alt),
          textInputAction: TextInputAction.next,
          maxLength: 200,
        ),
        const SizedBox(height: 16),
        SemanticTextField(
          controller: x,
          label: l10n.profileX,
          semanticLabel: l10n.profileX,
          helperText: l10n.profileX,
          prefixIcon: const Icon(Icons.alternate_email),
          textInputAction: TextInputAction.next,
          maxLength: 200,
        ),
        const SizedBox(height: 16),
        SemanticTextField(
          controller: youtube,
          label: l10n.profileYouTube,
          semanticLabel: l10n.profileYouTube,
          helperText: l10n.profileYouTube,
          prefixIcon: const Icon(Icons.play_circle),
          keyboardType: TextInputType.url,
          textInputAction: TextInputAction.next,
          maxLength: 200,
        ),
      ],
    );
  }
}
