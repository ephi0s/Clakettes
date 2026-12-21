import 'package:material_ui/material_ui.dart';
import '../l10n/app_localizations.dart';
import '../services/api_service.dart';
import '../models/form_definition_model.dart';
import '../widgets/reusable_widgets.dart';
import 'form_detail_tabs.dart';
import '../widgets/loading_skeleton.dart';
import '../widgets/error_state_widget.dart';

/// Pantalla con cuatro pestañas que gestiona un único formulario: detalles,
/// páginas, enlaces y respuestas enviadas.
class FormDetailScreen extends StatefulWidget {
  final int formId;
  const FormDetailScreen({super.key, required this.formId});

  @override
  State<FormDetailScreen> createState() => _FormDetailScreenState();
}

/// Mantiene el formulario cargado y el controlador de pestañas para las
/// cuatro pestañas.
class _FormDetailScreenState extends State<FormDetailScreen> with SingleTickerProviderStateMixin {
  final ApiService api = ApiService();
  late TabController _tabController;
  late FormDefinition _form;
  bool _isLoading = true;
  bool _hasError = false;
  bool _initialized = false;
  late AppLocalizations l10n;

  @override
  void initState() {
    super.initState();
    _tabController = TabController(length: 4, vsync: this);
  }

  @override
  void dispose() {
    _tabController.dispose();
    super.dispose();
  }

  @override
  void didChangeDependencies() {
    super.didChangeDependencies();
    l10n = AppLocalizations.of(context)!;
    if (!_initialized) {
      _initialized = true;
      _loadForm();
    }
  }

  /// Carga la definición completa del formulario para el id indicado.
  Future<void> _loadForm() async {
    if (!mounted) return;
    setState(() { _isLoading = true; _hasError = false; });
    try {
      _form = await api.getForm(widget.formId);
      if (!mounted) return;
      setState(() { _isLoading = false; });
    } catch (e) {
      debugPrint('Error: $e');
      if (!mounted) return;
      setState(() { _isLoading = false; _hasError = true; });
    }
  }

  @override
  Widget build(BuildContext context) {
    l10n = AppLocalizations.of(context)!;

    return Scaffold(
      appBar: AppBar(
        title: SemanticHeader(text: _isLoading ? '...' : _form.title),
        bottom: TabBar(
          controller: _tabController,
          tabs: [
            Tab(text: l10n.details, icon: const Icon(Icons.settings_outlined)),
            Tab(text: l10n.pagesTab, icon: const Icon(Icons.list_alt_outlined)),
            Tab(text: l10n.linksTab, icon: const Icon(Icons.link_outlined)),
            Tab(text: l10n.responsesTab, icon: const Icon(Icons.people_outline)),
          ],
        ),
      ),
      body: _isLoading
          ? const ListSkeleton()
          : _hasError
              ? ErrorStateWidget(onRetry: _loadForm)
              : TabBarView(
                  controller: _tabController,
                  children: [
                    DetailsTab(form: _form, onChanged: _loadForm),
                    PagesTab(form: _form, onChanged: _loadForm),
                    FormLinksTab(formId: widget.formId),
                    FormResponsesTab(formId: widget.formId, formTitle: _form.title),
                  ],
                ),
    );
  }
}
