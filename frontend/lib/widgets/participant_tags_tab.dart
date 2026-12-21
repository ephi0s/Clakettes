import 'package:file_picker/file_picker.dart';
import 'package:material_ui/material_ui.dart';

import '../l10n/app_localizations.dart';
import '../models/participant_tag_model.dart';
import '../services/api_service.dart';
import 'reusable_widgets.dart';
import 'tag_verification_dialog.dart';
import 'tag_verification_request_dialog.dart';

/// Pestaña de etiquetas de participante: carga sus datos y ejecuta las acciones.
class ParticipantTagsTab extends StatefulWidget {
  final int userId;
  final bool isOwnProfile;
  final bool canManageTags;
  final AppLocalizations l10n;

  const ParticipantTagsTab({
    super.key,
    required this.userId,
    required this.isOwnProfile,
    required this.canManageTags,
    required this.l10n,
  });

  @override
  State<ParticipantTagsTab> createState() => _ParticipantTagsTabState();
}

class _ParticipantTagsTabState extends State<ParticipantTagsTab> {
  List<UserParticipantTag> _tags = [];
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
      final result = await ApiService().getUserParticipantTags(widget.userId, size: 100);
      if (mounted) {
        setState(() {
          _tags = result.items;
          _loading = false;
        });
      }
    } catch (_) {
      if (mounted) setState(() => _loading = false);
    }
  }

  Future<void> _requestVerification(UserParticipantTag tag) async {
    if (tag.id == null) return;
    final data = await showDialog<Map<String, dynamic>>(
      context: context,
      builder: (_) => TagVerificationRequestDialog(l10n: l10n),
    );
    if (data == null) return;
    final method = data['method'] as String;
    final notes = data['notes'] as String;
    final documentFile = data['document_file'] as PlatformFile?;
    String? documentUrl;
    try {
      if (method == 'document' && documentFile != null) {
        documentUrl = await ApiService().uploadDocument(platformFileToXFile(documentFile));
      }
      await ApiService().requestTagVerification(
        widget.userId,
        tag.id!,
        method,
        documentUrl: documentUrl,
        notes: notes.isEmpty ? null : notes,
      );
      if (mounted) showAppSnack(context, l10n.requestSent);
      await _load();
    } catch (e) {
      if (mounted) showAppSnack(context, l10n.errorFor(e));
    }
  }

  Future<void> _verify(UserParticipantTag tag) async {
    if (tag.id == null) return;
    final data = await showDialog<Map<String, dynamic>>(
      context: context,
      builder: (_) => TagVerificationDialog(initialNotes: tag.verificationNotes, l10n: l10n),
    );
    if (data == null) return;
    final status = data['status'] as String;
    final notes = data['notes'] as String;
    try {
      await ApiService().verifyParticipantTag(
        widget.userId,
        tag.id!,
        status,
        notes: notes.isEmpty ? null : notes,
      );
      await _load();
    } catch (e) {
      if (mounted) showAppSnack(context, l10n.errorFor(e));
    }
  }

  Future<void> _assign() async {
    int? selectedTagId;
    try {
      final result = await ApiService().getParticipantTags(size: 100);
      if (!mounted) return;
      final tags = result.items;
      if (tags.isEmpty) {
        if (mounted) showAppSnack(context, l10n.noTagsAvailable);
        return;
      }
      selectedTagId = tags.first.id;
      final saved = await showDialog<bool>(
        context: context,
        builder: (ctx) => StatefulBuilder(
          builder: (ctx, setDialog) => AlertDialog(
            title: Text(l10n.assignTag),
            content: DropdownButtonFormField<int>(
              initialValue: selectedTagId,
              decoration: InputDecoration(labelText: l10n.participantTags),
              items: [
                for (final t in tags) DropdownMenuItem(value: t.id, child: Text(t.displayName)),
              ],
              onChanged: (v) => setDialog(() => selectedTagId = v),
            ),
            actions: [
              TextButton(onPressed: () => Navigator.pop(ctx, false), child: Text(l10n.cancel)),
              FilledButton(onPressed: () => Navigator.pop(ctx, true), child: Text(l10n.assignTag)),
            ],
          ),
        ),
      );
      if (saved != true || selectedTagId == null) return;
      await ApiService().assignParticipantTag(widget.userId, selectedTagId!, festivalId: null, isPrimary: false);
      await _load();
    } catch (e) {
      if (mounted) showAppSnack(context, l10n.errorFor(e));
    }
  }

  Future<void> _remove(UserParticipantTag tag) async {
    if (tag.id == null) return;
    try {
      await ApiService().removeParticipantTag(widget.userId, tag.id!);
      await _load();
    } catch (e) {
      if (mounted) showAppSnack(context, l10n.errorFor(e));
    }
  }

  @override
  Widget build(BuildContext context) {
    final theme = Theme.of(context);
    final colorScheme = theme.colorScheme;
    if (_loading) return const Center(child: CircularProgressIndicator());
    if (_tags.isEmpty) {
      return Center(
        child: Padding(
          padding: const EdgeInsets.all(32),
          child: Column(
            mainAxisSize: MainAxisSize.min,
            children: [
              Text(l10n.noParticipantTags,
                  style: theme.textTheme.bodyMedium?.copyWith(color: colorScheme.onSurfaceVariant)),
              if (widget.canManageTags) ...[
                const SizedBox(height: 16),
                OutlinedButton.icon(
                  icon: const Icon(Icons.add),
                  label: Text(l10n.assignTag),
                  onPressed: _assign,
                ),
              ],
            ],
          ),
        ),
      );
    }
    return Column(
      crossAxisAlignment: CrossAxisAlignment.start,
      children: [
        for (final t in _tags)
          Card(
            margin: const EdgeInsets.only(bottom: 8),
            child: ListTile(
              leading: Icon(
                t.isVerified
                    ? Icons.verified_rounded
                    : t.isPending
                        ? Icons.pending_rounded
                        : t.isRejected
                            ? Icons.cancel_rounded
                            : Icons.label_outline_rounded,
                color: t.isVerified
                    ? colorScheme.primary
                    : t.isRejected
                        ? colorScheme.error
                        : colorScheme.onSurfaceVariant,
              ),
              title: Text(t.label, style: const TextStyle(fontWeight: FontWeight.w600)),
              subtitle: Column(
                crossAxisAlignment: CrossAxisAlignment.start,
                mainAxisSize: MainAxisSize.min,
                children: [
                  Text(t.verificationStatus == 'verified'
                      ? l10n.verified
                      : t.verificationStatus == 'pending'
                          ? l10n.verificationPending
                          : t.verificationStatus == 'rejected'
                              ? l10n.verificationRejected
                              : l10n.unverified),
                  if (t.verificationNotes != null && t.verificationNotes!.isNotEmpty)
                    Text(t.verificationNotes!, style: theme.textTheme.bodySmall),
                  if (t.verificationDocumentUrl != null)
                    Text(l10n.documentUrl,
                        style: theme.textTheme.bodySmall?.copyWith(color: colorScheme.primary)),
                  if (t.verifiedBy != null)
                    Text('${l10n.verifiedBy}: ${t.verifiedBy}', style: theme.textTheme.bodySmall),
                ],
              ),
              trailing: Row(
                mainAxisSize: MainAxisSize.min,
                children: [
                  if (widget.isOwnProfile && !t.isVerified)
                    IconButton(
                      icon: const Icon(Icons.upload_file_outlined, size: 20),
                      tooltip: l10n.requestVerification,
                      onPressed: () => _requestVerification(t),
                    ),
                  if (widget.canManageTags) ...[
                    IconButton(
                      icon: const Icon(Icons.verified_outlined, size: 20),
                      tooltip: l10n.verify,
                      onPressed: () => _verify(t),
                    ),
                    IconButton(
                      icon: const Icon(Icons.delete_outline, size: 20),
                      tooltip: l10n.removeTag,
                      onPressed: () => _remove(t),
                    ),
                  ],
                ],
              ),
            ),
          ),
        if (widget.canManageTags) ...[
          const SizedBox(height: 8),
          OutlinedButton.icon(
            icon: const Icon(Icons.add),
            label: Text(l10n.assignTag),
            onPressed: _assign,
          ),
        ],
      ],
    );
  }
}
