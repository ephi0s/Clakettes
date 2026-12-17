import 'package:material_ui/material_ui.dart';
import 'package:image_picker/image_picker.dart';
import '../l10n/app_localizations.dart';
import '../models/festival_model.dart';
import '../models/festival_rulebook_model.dart';
import '../models/location_model.dart';
import '../services/api_service.dart';
import '../services/auth_service.dart';
import '../services/url_launcher_service.dart';
import '../widgets/reusable_widgets.dart';
import '../widgets/festival_info_card.dart';
import '../widgets/festival_header.dart';
import '../widgets/festival_gallery.dart';
import '../widgets/festival_management_section.dart';
import '../widgets/festival_edit_form.dart';
import '../widgets/location_selector.dart';
import '../widgets/festival_sections.dart';
import '../widgets/confirm_dialog.dart';
import '../widgets/open_in_maps_action.dart';
import '../widgets/publication_panel.dart';
import 'location_detail_screen.dart';

import 'festival_rulebooks_screen.dart';
import 'login_screen.dart';

/// Muestra y permite editar el perfil de un festival.
///
/// En modo lectura muestra el logo, el nombre, el estado, la descripción, la
/// ubicación, la web y las coordenadas. En modo edición muestra un formulario
/// con todos los campos. Incluye capacidad de eliminar con confirmación.
class FestivalProfileScreen extends StatefulWidget {
  final Festival festival;

  const FestivalProfileScreen({super.key, required this.festival});

  @override
  State<FestivalProfileScreen> createState() => _FestivalProfileScreenState();
}

/// Mantiene los datos del festival, los controladores del formulario de
/// edición, las imágenes de la galería y las localizaciones del festival;
/// carga las localizaciones y el estado de autenticación al iniciar.
class _FestivalProfileScreenState extends State<FestivalProfileScreen> {
  late String _tagline;
  late String _bannerUrl;
  Map<String, String> _socialLinks = {};
  late Festival _festival;
  List<String> _images = [];
  List<Location> _festivalLocations = [];
  bool _locationsLoading = true;
  List<FestivalRulebook> _rulebooks = [];
  bool _rulebooksLoading = true;

  final _editFormKey = GlobalKey<FestivalEditFormState>();
  bool _isEditing = false;
  bool _isSaving = false;
  bool _isLoggedIn = false;
  int? _currentUserId;
  bool _isAdmin = false;
  late AppLocalizations l10n;

  @override
  void initState() {
    super.initState();
    final f = widget.festival;
    _festival = widget.festival;
    _tagline = festivalTagline(f);
    _bannerUrl = festivalBannerUrl(f);
    _socialLinks = festivalSocialLinks(f);
    _images = List.from(f.images);
    _checkAuth();
    _loadFestivalLocations();
    _loadRulebooks();
  }

  Future<void> _checkAuth() async {
    final loggedIn = await AuthService().isLoggedIn();
    final current = await AuthService().getCurrentUser();
    if (mounted) {
      setState(() {
        _isLoggedIn = loggedIn;
        _currentUserId = current?.id;
        _isAdmin = current?.role == 'admin';
      });
    }
  }

  /// Ejecuta la acción si hay sesión iniciada; si no, pide al usuario que
  /// inicie sesión.
  void _requireAuthThen(VoidCallback action) {
    if (_isLoggedIn) {
      action();
    } else {
      showModalBottomSheet(
        context: context,
        isScrollControlled: true,
        shape: const RoundedRectangleBorder(
          borderRadius: BorderRadius.vertical(top: Radius.circular(24)),
        ),
        builder: (ctx) => LoginPromptSheet(onLogin: _navigateToLogin),
      );
    }
  }

  void _navigateToLogin() {
    Navigator.push(
      context,
      MaterialPageRoute(
        builder: (_) => LoginScreen(
          onLoginSuccess: () {
            Navigator.pop(context);
            _checkAuth();
          },
        ),
      ),
    );
  }

  @override
  void didChangeDependencies() {
    super.didChangeDependencies();
    l10n = AppLocalizations.of(context)!;
  }



  /// Valida y envía los campos editados del festival a través de la API.
  Future<void> _saveProfile() async {
    final payload = _editFormKey.currentState?.buildPayload();
    if (payload == null) return;
    final fid = _festival.id;
    if (fid == null) return;

    setState(() => _isSaving = true);

    try {
      await ApiService().updateFestival(fid, payload);

      if (mounted) {
        setState(() => _isEditing = false);
        showAppSnack(context, l10n.profileUpdated);
        Navigator.pop(context, true);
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

  Future<void> _openInMaps(double lat, double lng, String label) =>
      openInMaps(lat, lng, label: label);

  Future<void> _openWebsite(String url) => openUrl(url);

  /// Carga las localizaciones asociadas al festival desde la API.
  Future<void> _loadFestivalLocations() async {
    final id = _festival.id;
    if (id == null) {
      if (mounted) setState(() => _locationsLoading = false);
      return;
    }
    try {
      final locations = await ApiService().getFestivalLocations(id);
      if (mounted) {
        setState(() {
          _festivalLocations = locations;
          _locationsLoading = false;
        });
      }
    } catch (e) {
      debugPrint('Error: $e');
      if (mounted) setState(() => _locationsLoading = false);
    }
  }

  /// Carga las bases publicadas del festival desde la API.
  Future<void> _loadRulebooks() async {
    final id = _festival.id;
    if (id == null) {
      if (mounted) setState(() => _rulebooksLoading = false);
      return;
    }
    try {
      final result = await ApiService().getRulebooks(id, size: 100);
      if (mounted) {
        setState(() {
          _rulebooks = result.items;
          _rulebooksLoading = false;
        });
      }
    } catch (e) {
      debugPrint('Error: $e');
      if (mounted) setState(() => _rulebooksLoading = false);
    }
  }

  void _openRulebooks() {
    final id = _festival.id;
    if (id == null) return;
    Navigator.push(
      context,
      MaterialPageRoute(
        builder: (_) => FestivalRulebooksScreen(festivalId: id, festivalName: _festival.name),
      ),
    ).then((_) => _loadRulebooks());
  }

  /// Selecciona una localización mediante el selector y la vincula al festival.
  Future<void> _addFestivalLocation() async {
    _requireAuthThen(() async {
      await LocationSelector.show(
        context,
        onSelected: (location) async {
          try {
            final fid = _festival.id;
            final lid = location.id;
            if (fid == null || lid == null) return;
            await ApiService().addFestivalLocation(
              fid,
              lid,
            );
            await _loadFestivalLocations();
            if (mounted) {
              showAppSnack(context, l10n.profileUpdated);
            }
          } catch (e) {
            debugPrint('Error: $e');
            if (mounted) {
              showAppSnack(context, l10n.loadError);
            }
          }
        },
      );
    });
  }

  /// Desvincula una localización del festival tras un diálogo de confirmación.
  Future<void> _removeFestivalLocation(Location location) async {
    final festivalId = _festival.id;
    final locationId = location.id;
    if (festivalId == null || locationId == null) return;
    final confirmed = await showConfirmDialog(
      context,
      title: l10n.delete,
      message: l10n.deleteEntityMessage(location.name),
    );
    if (!confirmed) return;
    try {
      await ApiService().removeFestivalLocation(festivalId, locationId);
      await _loadFestivalLocations();
      if (mounted) {
        showAppSnack(context, l10n.profileUpdated);
      }
    } catch (e) {
      debugPrint('Error: $e');
      if (mounted) {
        showAppSnack(context, l10n.loadError);
      }
    }
  }

  void _openLocationDetail(Location location) {
    if (location.id == null) return;
    Navigator.push(
      context,
      MaterialPageRoute(
        builder: (_) => LocationDetailScreen(locationId: location.id!),
      ),
    );
  }

  /// Selecciona y sube una imagen de galería para el festival.
  Future<void> _addImage() async {
    final picker = ImagePicker();
    final picked = await picker.pickImage(source: ImageSource.gallery);
    if (picked == null) return;
    try {
      final updated = await ApiService().uploadFestivalImage(
        _festival.id!,
        picked,
      );
      if (mounted) setState(() => _images = List.from(updated.images));
    } catch (e) {
      debugPrint('Error: $e');
      if (mounted) {
        showAppSnack(context, l10n.loadError);
      }
    }
  }

  Future<void> _removeImage(String url) async {
    try {
      final updated = await ApiService().deleteFestivalImage(
        _festival.id!,
        url,
      );
      if (mounted) setState(() => _images = List.from(updated.images));
    } catch (e) {
      debugPrint('Error: $e');
      if (mounted) {
        showAppSnack(context, l10n.loadError);
      }
    }
  }

  /// Elimina el festival tras la confirmación y se cierra con `true`.
  Future<void> _deleteFestival() async {
    final confirmed = await showConfirmDialog(
      context,
      title: l10n.delete,
      message: l10n.confirmDelete,
    );
    if (!confirmed) return;
    final fid = _festival.id;
    if (fid == null) return;

    try {
      await ApiService().deleteFestival(fid);
      if (mounted) {
        Navigator.pop(context, true);
      }
    } catch (e) {
      debugPrint('Error: $e');
      if (mounted) {
        showAppSnack(context, l10n.loadError);
      }
    }
  }

  @override
  Widget build(BuildContext context) {
    final theme = Theme.of(context);
    final colorScheme = theme.colorScheme;
    final l10n = AppLocalizations.of(context)!;

    return Scaffold(
      appBar: AppBar(
        title: SemanticHeader(text: l10n.festivalProfile),
        actions: [
          if (_isEditing)
            Semantics(
              label: l10n.save,
              child: Tooltip(
                message: l10n.save,
                child: IconButton(
                  icon: _isSaving
                      ? const SizedBox(
                          height: 20,
                          width: 20,
                          child: CircularProgressIndicator(strokeWidth: 2),
                        )
                      : const Icon(Icons.save),
                  onPressed: _isSaving ? null : _saveProfile,
                ),
              ),
            )
          else ...[
              Semantics(
                label: l10n.delete,
                child: Tooltip(
                  message: l10n.delete,
                  child: IconButton(
                    icon: const Icon(Icons.delete_outline),
                    onPressed: () => _requireAuthThen(_deleteFestival),
                  ),
                ),
              ),
              Semantics(
                label: l10n.edit,
                child: Tooltip(
                  message: l10n.edit,
                  child: IconButton(
                    icon: const Icon(Icons.edit),
                    onPressed: () => _requireAuthThen(() => setState(() => _isEditing = true)),
                  ),
                ),
              ),
          ],
        ],
      ),
      body: LayoutBuilder(
        builder: (context, constraints) {
          final isWide = constraints.maxWidth > 800;
          return Center(
            child: ConstrainedBox(
              constraints: const BoxConstraints(maxWidth: 800),
              child: SingleChildScrollView(
                padding: const EdgeInsets.all(24),
                child: _isEditing
                    ? FestivalEditForm(
                        key: _editFormKey,
                        festival: _festival,
                        images: _images,
                        onAddImage: _addImage,
                        onRemoveImage: _removeImage,
                        l10n: l10n,
                      )
                    : _buildReadView(theme, colorScheme, isWide),
              ),
            ),
          );
        },
      ),
    );
  }

  Widget _buildReadView(ThemeData theme, ColorScheme colorScheme, bool isWide) {
    final f = _festival;
    final bannerUrl = _bannerUrl;
    final tagline = _tagline;
    final social = _socialLinks;
    return Form(
      child: Column(
        crossAxisAlignment: CrossAxisAlignment.center,
        children: [
          FestivalHeader(
            festival: f,
            bannerUrl: bannerUrl,
            tagline: tagline,
            socialLinks: social,
            imageCount: _images.length,
            locationCount: _festivalLocations.length,
            rulebookCount: _rulebooks.length,
            isLoggedIn: _isLoggedIn,
            isAdmin: _isAdmin,
            onOpenWebsite: _openWebsite,
            l10n: l10n,
          ),
          const SizedBox(height: 24),
          FestivalInfoCard(
            festival: f,
            l10n: l10n,
            onOpenWebsite: _openWebsite,
            onOpenInMaps: _openInMaps,
          ),
          const SizedBox(height: 24),
          FestivalLocationsSection(
            l10n: l10n,
            locations: _festivalLocations,
            loading: _locationsLoading,
            isLoggedIn: _isLoggedIn,
            onAdd: _addFestivalLocation,
            onRemove: _removeFestivalLocation,
            onOpen: _openLocationDetail,
          ),
          const SizedBox(height: 24),
          RulebooksSection(
            l10n: l10n,
            rulebooks: _rulebooks,
            loading: _rulebooksLoading,
            onOpenList: _openRulebooks,
            onOpenUrl: _openWebsite,
          ),
          const SizedBox(height: 24),
          SemanticHeader(text: l10n.profilePublications, style: theme.textTheme.titleSmall?.copyWith(color: colorScheme.primary)),
          const SizedBox(height: 12),
          PublicationPanel(
            scopeFestivalId: f.id,
            canModerate: _isLoggedIn,
            currentUserId: _currentUserId,
          ),
          if (_images.isNotEmpty) ...[
            const SizedBox(height: 24),
            FestivalGallery(images: _images),
          ],
          if (_isLoggedIn) ...[
            const SizedBox(height: 24),
            FestivalManagementSection(
              festival: f,
              onOpenRulebooks: _openRulebooks,
              l10n: l10n,
            ),
          ],
          ],
        ),
      );
    }
}
