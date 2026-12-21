import 'package:material_ui/material_ui.dart';
import '../l10n/app_localizations.dart';
import '../services/api_service.dart';
import '../services/file_downloader.dart';
import '../models/registration_form_model.dart';
import '../widgets/reusable_widgets.dart';
import '../widgets/empty_state_widget.dart';
import '../widgets/loading_skeleton.dart';
import '../widgets/error_state_widget.dart';
import '../widgets/confirm_dialog.dart';
import 'registration_form_detail_screen.dart';

/// Lista los formularios de inscripción de un festival y permite crearlos,
/// editarlos y eliminarlos.
class RegistrationFormsScreen extends StatefulWidget {
  final int festivalId;
  final String festivalName;
  const RegistrationFormsScreen({super.key, required this.festivalId, required this.festivalName});

  @override
  State<RegistrationFormsScreen> createState() => _RegistrationFormsScreenState();
}

/// Estado de [RegistrationFormsScreen]. Carga los formularios del festival en
/// el primer build y se refresca tras crear, editar o eliminar.
class _RegistrationFormsScreenState extends State<RegistrationFormsScreen> {
  final ApiService api = ApiService();
  List<RegistrationForm> _forms = [];
  bool _isLoading = true;
  bool _hasError = false;
  bool _isExporting = false;
  bool _initialized = false;
  late AppLocalizations l10n;

  @override
  void didChangeDependencies() {
    super.didChangeDependencies();
    l10n = AppLocalizations.of(context)!;
    if (!_initialized) {
      _initialized = true;
      _loadData();
    }
  }

  /// Obtiene los formularios de inscripción del festival de la API.
  Future<void> _loadData() async {
    if (!mounted) return;
    setState(() { _isLoading = true; _hasError = false; });
    try {
      final result = await api.getRegistrationForms(widget.festivalId, size: 100);
      if (!mounted) return;
      setState(() { _forms = result.items; _isLoading = false; });
    } catch (e) {
      debugPrint('Error: $e');
      if (!mounted) return;
      setState(() { _isLoading = false; _hasError = true; });
    }
  }

  /// Muestra un diálogo para título/descripción y crea el formulario al confirmar.
  Future<void> _createForm() async {
    final titleCtl = TextEditingController();
    final descCtl = TextEditingController();
    Map<String, String>? result;
    try {
      result = await showDialog<Map<String, String>>(
        context: context,
        builder: (ctx) => AlertDialog(
          title: Text(l10n.newRegistrationForm),
          content: SingleChildScrollView(
            child: Column(mainAxisSize: MainAxisSize.min, children: [
              SemanticTextField(controller: titleCtl, label: l10n.titleRequired, semanticLabel: l10n.formTitle, helperText: l10n.formTitle),
              const SizedBox(height: 12),
              SemanticTextField(controller: descCtl, label: l10n.description, semanticLabel: l10n.description, helperText: l10n.optionalDescription),
            ]),
          ),
          actions: [
            TextButton(onPressed: () => Navigator.pop(ctx), child: Text(l10n.cancel)),
            FilledButton(
              onPressed: () {
                if (titleCtl.text.trim().isEmpty) return;
                Navigator.pop(ctx, {'title': titleCtl.text.trim(), 'description': descCtl.text.trim()});
              },
              child: Text(l10n.create),
            ),
          ],
        ),
      );
    } finally {
      titleCtl.dispose();
      descCtl.dispose();
    }
    if (result == null) return;
    try {
      final form = await api.createRegistrationForm(
        widget.festivalId,
        RegistrationForm(festivalId: widget.festivalId, title: result['title']!, description: result['description']),
      );
      if (mounted) _openFormDetail(form);
    } catch (e) {
      if (mounted) showAppSnack(context, l10n.errorFor(e));
    }
  }

  /// Abre el editor de detalle del formulario y recarga la lista si cambió.
  Future<void> _openFormDetail(RegistrationForm form) async {
    if (form.id == null) return;
    final changed = await Navigator.push<bool>(
      context,
      MaterialPageRoute(
          builder: (_) => RegistrationFormDetailScreen(formId: form.id!, festivalName: widget.festivalName)),
    );
    if (changed == true) _loadData();
  }

  /// Pide confirmación y elimina el formulario indicado.
  Future<void> _deleteForm(RegistrationForm form) async {
    if (form.id == null) return;
    final confirm = await showConfirmDialog(context, title: l10n.deleteForm, message: l10n.deleteFormMessage(form.title));
    if (confirm == true) {
      await api.deleteRegistrationForm(form.id!);
      _loadData();
    }
  }

  /// Descarga las inscripciones del festival en [format] (`csv` o `pdf`).
  Future<void> _exportRegistrations(String format) async {
    if (_isExporting) return;
    setState(() { _isExporting = true; });
    try {
      final bytes = await api.getBytes('/festivals/${widget.festivalId}/registrations/export/$format');
      await downloadFile(bytes, format == 'csv' ? 'registrations.csv' : 'registrations.pdf');
      if (!mounted) return;
      setState(() { _isExporting = false; });
      showAppSnack(context, l10n.exportSuccess);
    } catch (e) {
      debugPrint('Error: $e');
      if (!mounted) return;
      setState(() { _isExporting = false; });
      showAppSnack(context, l10n.errorFor(e));
    }
  }

  @override
  Widget build(BuildContext context) {
    l10n = AppLocalizations.of(context)!;
    final theme = Theme.of(context);

    return Scaffold(
      appBar: AppBar(
        title: SemanticHeader(text: '${l10n.festivals} — ${widget.festivalName}'),
        actions: [
          IconButton(
            icon: const Icon(Icons.table_chart_outlined),
            tooltip: l10n.exportCsv,
            onPressed: _isExporting ? null : () => _exportRegistrations('csv'),
          ),
          IconButton(
            icon: const Icon(Icons.picture_as_pdf_outlined),
            tooltip: l10n.exportPdf,
            onPressed: _isExporting ? null : () => _exportRegistrations('pdf'),
          ),
        ],
        bottom: PreferredSize(
          preferredSize: const Size.fromHeight(24),
          child: Padding(
            padding: const EdgeInsets.only(bottom: 8),
            child: Text(l10n.registrationFormCount(_forms.length), style: TextStyle(color: theme.colorScheme.onSurfaceVariant)),
          ),
        ),
      ),
      body: _isLoading
          ? const ListSkeleton()
          : _hasError
              ? ErrorStateWidget(onRetry: _loadData)
              : RefreshIndicator(
                  onRefresh: _loadData,
                  child: _forms.isEmpty
                      ? EmptyStateWidget(icon: Icons.assignment_outlined, title: l10n.noRegistrationForms, subtitle: l10n.createOneToStart)
                      : ListView.builder(
                          padding: const EdgeInsets.all(16),
                          itemCount: _forms.length,
                          itemBuilder: (ctx, i) {
                            final f = _forms[i];
                            return Card(
                              margin: const EdgeInsets.only(bottom: 12),
                              child: ListTile(
                                leading: CircleAvatar(
                                  child: Icon(
                                    f.isActive ? Icons.check_circle_outline : Icons.block,
                                    color: Colors.white,
                                  ),
                                ),
                                title: Text(f.title, style: const TextStyle(fontWeight: FontWeight.w600)),
                                subtitle: Text(
                                  '${f.sections.length} ${l10n.sectionCount(f.sections.length)} • ${f.isActive ? l10n.active : l10n.inactive}',
                                ),
                                trailing: Row(mainAxisSize: MainAxisSize.min, children: [
                                  IconButton(
                                    icon: const Icon(Icons.edit_outlined),
                                    tooltip: l10n.editForm,
                                    onPressed: () => _openFormDetail(f),
                                  ),
                                  IconButton(
                                    icon: const Icon(Icons.delete_outline),
                                    tooltip: l10n.delete,
                                    onPressed: () => _deleteForm(f),
                                  ),
                                ]),
                                onTap: () => _openFormDetail(f),
                              ),
                            );
                          },
                        ),
                ),
      floatingActionButton: FloatingActionButton(onPressed: _createForm, tooltip: l10n.createForm, child: const Icon(Icons.add)),
    );
  }
}
