import 'package:material_ui/material_ui.dart';

import '../l10n/app_localizations.dart';
import '../models/award_model.dart';
import '../services/api_service.dart';
import 'reusable_widgets.dart';

/// Diálogo de creación/edición de un premio. Devuelve `true` al guardar.
class AwardWizardDialog extends StatefulWidget {
  final Award? existing;
  final int festivalId;
  final ApiService api;
  final AppLocalizations l10n;

  const AwardWizardDialog({
    super.key,
    this.existing,
    required this.festivalId,
    required this.api,
    required this.l10n,
  });

  @override
  State<AwardWizardDialog> createState() => _AwardWizardDialogState();
}

class _AwardWizardDialogState extends State<AwardWizardDialog> {
  final formKey = GlobalKey<FormState>();
  late final TextEditingController nameCtl;
  late final TextEditingController catCtl;
  late final TextEditingController yearCtl;
  late final TextEditingController posCtl;
  late final TextEditingController prizeCtl;
  late final TextEditingController descCtl;
  late final TextEditingController tagsCtl;
  late final TextEditingController shortCtl;
  late final TextEditingController userCtl;
  late final TextEditingController eventCtl;
  late bool isWinner;
  late bool isPublic;
  late bool isVerified;

  Award? get existing => widget.existing;

  @override
  void initState() {
    super.initState();
    nameCtl = TextEditingController(text: existing?.awardName ?? '');
    catCtl = TextEditingController(text: existing?.awardCategory ?? '');
    yearCtl = TextEditingController(text: existing?.year?.toString() ?? '');
    posCtl = TextEditingController(text: existing?.position?.toString() ?? '');
    prizeCtl = TextEditingController(text: existing?.prizeAmount ?? '');
    descCtl = TextEditingController(text: existing?.description ?? '');
    tagsCtl = TextEditingController(text: existing?.eligibilityTags.join(', ') ?? '');
    shortCtl = TextEditingController(text: existing?.shortfilmId?.toString() ?? '');
    userCtl = TextEditingController(text: existing?.userId?.toString() ?? '');
    eventCtl = TextEditingController(text: existing?.eventId?.toString() ?? '');
    isWinner = existing?.isWinner ?? false;
    isPublic = existing?.isPublic ?? true;
    isVerified = existing?.isVerified ?? false;
  }

  @override
  void dispose() {
    for (final ctl in [
      nameCtl, catCtl, yearCtl, posCtl, prizeCtl,
      descCtl, tagsCtl, shortCtl, userCtl, eventCtl,
    ]) {
      ctl.dispose();
    }
    super.dispose();
  }

  Future<void> _save() async {
    final l10n = widget.l10n;
    if (!(formKey.currentState?.validate() ?? false)) return;
    final year = int.tryParse(yearCtl.text.trim());
    final pos = int.tryParse(posCtl.text.trim());
    final shortId = int.tryParse(shortCtl.text.trim());
    final userId = int.tryParse(userCtl.text.trim());
    final eventId = int.tryParse(eventCtl.text.trim());
    final tags = tagsCtl.text
        .split(',')
        .map((t) => t.trim())
        .where((t) => t.isNotEmpty)
        .toList();
    try {
      if (existing == null || existing!.id == null) {
        await widget.api.createAward(
          widget.festivalId,
          Award(
            festivalId: widget.festivalId,
            awardName: nameCtl.text.trim(),
            awardCategory: catCtl.text.trim().isEmpty ? null : catCtl.text.trim(),
            year: year,
            position: pos,
            isWinner: isWinner,
            prizeAmount: prizeCtl.text.trim().isEmpty ? null : prizeCtl.text.trim(),
            description: descCtl.text.trim().isEmpty ? null : descCtl.text.trim(),
            shortfilmId: shortId,
            userId: userId,
            eventId: eventId,
            isPublic: isPublic,
            isVerified: isVerified,
            eligibilityTags: tags,
          ),
        );
      } else {
        await widget.api.updateAward(existing!.id!, {
          'award_name': nameCtl.text.trim(),
          'award_category': catCtl.text.trim().isEmpty ? null : catCtl.text.trim(),
          'year': year,
          'position': pos,
          'is_winner': isWinner,
          'prize_amount': prizeCtl.text.trim().isEmpty ? null : prizeCtl.text.trim(),
          'description': descCtl.text.trim().isEmpty ? null : descCtl.text.trim(),
          'shortfilm_id': shortId,
          'user_id': userId,
          'event_id': eventId,
          'is_public': isPublic,
          'is_verified': isVerified,
          'eligibility_tags': tags,
        });
      }
      if (mounted) Navigator.pop(context, true);
    } catch (e) {
      if (mounted) showAppSnack(context, l10n.errorFor(e));
    }
  }

  @override
  Widget build(BuildContext context) {
    final l10n = widget.l10n;
    return AlertDialog(
      title: Text(existing == null ? l10n.newAward : l10n.edit),
      content: SizedBox(
        width: 480,
        child: SingleChildScrollView(
          child: Form(
            key: formKey,
            child: Column(
              mainAxisSize: MainAxisSize.min,
              crossAxisAlignment: CrossAxisAlignment.start,
              children: [
                SemanticHeader(
                    text: l10n.awardPrize,
                    style: Theme.of(context).textTheme.titleSmall?.copyWith(fontWeight: FontWeight.w700)),
                const SizedBox(height: 8),
                Semantics(
                  label: l10n.awardName,
                  child: TextFormField(
                    controller: nameCtl,
                    decoration: InputDecoration(labelText: l10n.awardNameRequired, helperText: l10n.awardName),
                    textInputAction: TextInputAction.next,
                    validator: (v) => (v == null || v.trim().isEmpty) ? l10n.awardNameRequired : null,
                  ),
                ),
                const SizedBox(height: 8),
                SemanticTextField(
                    controller: catCtl,
                    label: l10n.category,
                    semanticLabel: l10n.category,
                    helperText: l10n.category,
                    textInputAction: TextInputAction.next),
                const SizedBox(height: 8),
                Row(
                  children: [
                    Expanded(
                      child: SemanticTextField(
                          controller: yearCtl,
                          label: l10n.awardYear,
                          semanticLabel: l10n.awardYear,
                          helperText: l10n.awardYearExample,
                          keyboardType: TextInputType.number,
                          textInputAction: TextInputAction.next),
                    ),
                    const SizedBox(width: 8),
                    Expanded(
                      child: SemanticTextField(
                          controller: posCtl,
                          label: l10n.awardPosition,
                          semanticLabel: l10n.awardPosition,
                          helperText: l10n.optional,
                          keyboardType: TextInputType.number,
                          textInputAction: TextInputAction.next),
                    ),
                  ],
                ),
                const Divider(height: 24),
                SemanticHeader(
                    text: l10n.winner,
                    style: Theme.of(context).textTheme.titleSmall?.copyWith(fontWeight: FontWeight.w700)),
                SwitchListTile(
                  title: Text(isWinner ? l10n.winner : l10n.nominee),
                  subtitle: Text(l10n.winner),
                  value: isWinner,
                  onChanged: (v) => setState(() => isWinner = v),
                ),
                SemanticTextField(
                    controller: prizeCtl,
                    label: l10n.awardPrize,
                    semanticLabel: l10n.awardPrize,
                    helperText: l10n.awardPrizeExample,
                    textInputAction: TextInputAction.next),
                const SizedBox(height: 8),
                SemanticTextField(
                    controller: descCtl,
                    label: l10n.description,
                    semanticLabel: l10n.description,
                    helperText: l10n.optional,
                    maxLines: 3),
                const SizedBox(height: 8),
                SemanticTextField(
                    controller: tagsCtl,
                    label: l10n.eligibilityTags,
                    semanticLabel: l10n.eligibilityTags,
                    helperText: l10n.eligibilityTagsHint,
                    textInputAction: TextInputAction.next),
                const SizedBox(height: 8),
                Row(
                  children: [
                    Expanded(
                      child: SemanticTextField(
                          controller: shortCtl,
                          label: l10n.awardShortFilmId,
                          semanticLabel: l10n.awardShortFilmId,
                          keyboardType: TextInputType.number),
                    ),
                    const SizedBox(width: 8),
                    Expanded(
                      child: SemanticTextField(
                          controller: userCtl,
                          label: l10n.awardUserId,
                          semanticLabel: l10n.awardUserId,
                          keyboardType: TextInputType.number),
                    ),
                    const SizedBox(width: 8),
                    Expanded(
                      child: SemanticTextField(
                          controller: eventCtl,
                          label: l10n.awardEventId,
                          semanticLabel: l10n.awardEventId,
                          keyboardType: TextInputType.number),
                    ),
                  ],
                ),
                SwitchListTile(
                  title: Text(isPublic ? l10n.public : l10n.hidden),
                  subtitle: Text(l10n.isVisible),
                  value: isPublic,
                  onChanged: (v) => setState(() => isPublic = v),
                ),
                SwitchListTile(
                  title: Text(isVerified ? l10n.verified : l10n.unverified),
                  subtitle: Text(l10n.verified),
                  value: isVerified,
                  onChanged: (v) => setState(() => isVerified = v),
                ),
              ],
            ),
          ),
        ),
      ),
      actions: [
        TextButton(onPressed: () => Navigator.pop(context, false), child: Text(l10n.cancel)),
        FilledButton(onPressed: _save, child: Text(l10n.save)),
      ],
    );
  }
}
