import 'package:flutter/services.dart';
import 'package:material_ui/material_ui.dart';
import '../l10n/app_localizations.dart';
import '../models/event_model.dart';
import '../services/api_service.dart';
import '../services/file_downloader.dart';
import 'empty_state_widget.dart';
import 'reusable_widgets.dart';

/// Pestaña de operativa admin: reservas, asistentes, check-in, VIP e invitados.
class EventAttendanceTab extends StatefulWidget {
  final int eventId;
  final VoidCallback onChanged;

  const EventAttendanceTab({
    super.key,
    required this.eventId,
    required this.onChanged,
  });

  @override
  State<EventAttendanceTab> createState() => _EventAttendanceTabState();
}

class _EventAttendanceTabState extends State<EventAttendanceTab>
    with SingleTickerProviderStateMixin {
  final ApiService api = ApiService();
  late TabController _tabController;
  late AppLocalizations l10n;
  PaginatedResult<EventReservation> _reservations =
      PaginatedResult(items: [], total: 0, pages: 0);
  PaginatedResult<Map<String, dynamic>> _attendees =
      PaginatedResult(items: [], total: 0, pages: 0);
  Map<String, dynamic> _counts = {};
  String? _reservationStatus;
  String? _attendeeStatus;
  bool _includeHidden = false;
  bool _isLoading = true;

  @override
  void initState() {
    super.initState();
    _tabController = TabController(length: 2, vsync: this);
    _loadAll();
  }

  @override
  void dispose() {
    _tabController.dispose();
    super.dispose();
  }

  Future<void> _loadAll() async {
    if (!mounted) return;
    setState(() => _isLoading = true);
    try {
      final results = await Future.wait([
        api.getEventReservations(widget.eventId, status: _reservationStatus),
        api.getEventAttendees(widget.eventId,
            status: _attendeeStatus, includeHidden: _includeHidden),
        api.getAttendeeCounts(widget.eventId),
      ]);
      if (!mounted) return;
      setState(() {
        _reservations = results[0] as PaginatedResult<EventReservation>;
        _attendees = results[1] as PaginatedResult<Map<String, dynamic>>;
        _counts = results[2] as Map<String, dynamic>;
        _isLoading = false;
      });
    } catch (e) {
      debugPrint('Error: $e');
      if (mounted) setState(() => _isLoading = false);
    }
  }

  Future<void> _runAction(Future<void> Function() action) async {
    try {
      await action();
      await _loadAll();
      widget.onChanged();
      if (mounted) showAppSnack(context, l10n.saved);
    } catch (e) {
      if (mounted) showAppSnack(context, l10n.errorFor(e));
    }
  }

  Future<void> _confirmReservation(int id) =>
      _runAction(() async => api.confirmReservation(id));

  Future<void> _cancelReservation(int id) =>
      _runAction(() async => api.cancelReservation(id));

  Future<void> _deleteReservation(int id) =>
      _runAction(() => api.deleteReservation(id));

  Future<void> _checkIn(int id) =>
      _runAction(() async => api.checkInAttendee(id));

  Future<void> _deleteAttendee(int id) =>
      _runAction(() => api.deleteAttendee(id));

  Future<void> _assignVip() async {
    final fields = await showDialog<Map<String, dynamic>>(
      context: context,
      builder: (_) => const _VipAssignDialog(),
    );
    if (fields == null) return;
    await _runAction(() async => api.assignVip(widget.eventId,
        userId: fields['user_id'] as int,
        seatId: fields['seat_id'] as int?,
        ticketTypeId: fields['ticket_type_id'] as int?,
        isHidden: fields['is_hidden'] == true));
  }

  Future<void> _addGuest() async {
    final fields = await showDialog<Map<String, dynamic>>(
      context: context,
      builder: (_) => const _GuestCreateDialog(),
    );
    if (fields == null) return;
    await _runAction(() async =>
        api.createEventAttendee(widget.eventId, fields));
  }

  Future<void> _editAttendee(Map<String, dynamic> attendee) async {
    final fields = await showDialog<Map<String, dynamic>>(
      context: context,
      builder: (_) => _AttendeeEditDialog(attendee: attendee),
    );
    if (fields == null) return;
    await _runAction(() async =>
        api.updateAttendee(attendee['id'] as int, fields));
  }

  Future<void> _showTicketCode(Map<String, dynamic> attendee) async {
    try {
      final ticket = await api.getAttendeeTicket(attendee['id'] as int);
      if (!mounted) return;
      await showDialog<void>(
        context: context,
        builder: (_) => _TicketCodeDialog(code: ticket['code']?.toString() ?? ''),
      );
    } catch (e) {
      if (mounted) showAppSnack(context, l10n.errorFor(e));
    }
  }

  Future<void> _checkInByCode() async {
    final code = await showDialog<String>(
      context: context,
      builder: (_) => const _CodeCheckInDialog(),
    );
    if (code == null || code.trim().isEmpty) return;
    await _runAction(() async =>
        api.checkInByCode(widget.eventId, code));
  }

  @override
  Widget build(BuildContext context) {
    l10n = AppLocalizations.of(context)!;
    return Column(
      children: [
        TabBar(
          controller: _tabController,
          tabs: [
            Tab(text: '${l10n.reservations} (${_reservations.total})'),
            Tab(text: '${l10n.attendees} (${_attendees.total})'),
          ],
        ),
        Expanded(
          child: _isLoading
              ? const Center(child: CircularProgressIndicator())
              : TabBarView(
                  controller: _tabController,
                  children: [_buildReservations(), _buildAttendees()],
                ),
        ),
      ],
    );
  }

  Widget _buildReservations() {
    return Column(
      children: [
        Wrap(
          spacing: 8,
          children: [
            for (final status in [null, 'pending', 'confirmed', 'cancelled'])
              FilterChip(
                label: Text(status ?? l10n.all),
                selected: _reservationStatus == status,
                onSelected: (_) {
                  setState(() => _reservationStatus = status);
                  _loadAll();
                },
              ),
          ],
        ),
        Expanded(
          child: _reservations.items.isEmpty
              ? EmptyStateWidget(
                  icon: Icons.event_note_outlined,
                  title: l10n.noReservations,
                  subtitle: '')
              : ListView.builder(
                  padding: const EdgeInsets.all(12),
                  itemCount: _reservations.items.length,
                  itemBuilder: (ctx, i) {
                    final r = _reservations.items[i];
                    return Card(
                      margin: const EdgeInsets.only(bottom: 8),
                      child: ListTile(
                        title: Text('#${r.id} · ${r.status}',
                            style: const TextStyle(fontWeight: FontWeight.w600)),
                        subtitle: Text(l10n.capacityFormat(r.totalQuantity)),
                        trailing: Row(
                          mainAxisSize: MainAxisSize.min,
                          children: [
                            if (r.status == 'pending' && r.id != null)
                              IconButton(
                                icon: const Icon(Icons.check_outlined, size: 20),
                                tooltip: l10n.confirm,
                                onPressed: () => _confirmReservation(r.id!),
                              ),
                            if (r.status != 'cancelled' && r.id != null)
                              IconButton(
                                icon: const Icon(Icons.cancel_outlined, size: 20),
                                tooltip: l10n.cancel,
                                onPressed: () => _cancelReservation(r.id!),
                              ),
                            if (r.id != null)
                              IconButton(
                                icon: const Icon(Icons.delete_outline, size: 20),
                                tooltip: l10n.delete,
                                onPressed: () => _deleteReservation(r.id!),
                              ),
                          ],
                        ),
                      ),
                    );
                  },
                ),
        ),
      ],
    );
  }

  Widget _buildAttendees() {
    return Column(
      children: [
        Padding(
          padding: const EdgeInsets.symmetric(horizontal: 12, vertical: 6),
          child: Wrap(
            spacing: 8,
            runSpacing: 8,
            crossAxisAlignment: WrapCrossAlignment.center,
            children: [
              FilledButton.tonalIcon(
                onPressed: _assignVip,
                icon: const Icon(Icons.star_outline, size: 18),
                label: Text(l10n.assignVip),
              ),
              FilledButton.tonalIcon(
                onPressed: _addGuest,
                icon: const Icon(Icons.person_add_outlined, size: 18),
                label: Text(l10n.addGuest),
              ),
              ActionChip(
                label: Text(l10n.checkInByCode),
                onPressed: _checkInByCode,
              ),
              ActionChip(
                label: Text(l10n.exportAttendees),
                onPressed: () async {
                  try {
                    final bytes =
                        await api.exportEventAttendeesCsv(widget.eventId);
                    await downloadFile(bytes, 'attendees.csv');
                  } catch (e) {
                    if (mounted) showAppSnack(context, l10n.errorFor(e));
                  }
                },
              ),
            ],
          ),
        ),
        if (_counts.isNotEmpty)
          Padding(
            padding: const EdgeInsets.symmetric(horizontal: 12),
            child: Card(
              child: Padding(
                padding: const EdgeInsets.all(10),
                child: Wrap(
                  spacing: 12,
                  children: [
                    for (final entry in _counts.entries)
                      Text('${entry.key}: ${entry.value}',
                          style: Theme.of(context).textTheme.bodySmall),
                  ],
                ),
              ),
            ),
          ),
        Wrap(
          spacing: 8,
          children: [
            for (final status in [null, 'registered', 'attended', 'no_show', 'cancelled'])
              FilterChip(
                label: Text(status ?? l10n.all),
                selected: _attendeeStatus == status,
                onSelected: (_) {
                  setState(() => _attendeeStatus = status);
                  _loadAll();
                },
              ),
            FilterChip(
              label: Text(l10n.showHidden),
              selected: _includeHidden,
              onSelected: (v) {
                setState(() => _includeHidden = v);
                _loadAll();
              },
            ),
          ],
        ),
        Expanded(
          child: _attendees.items.isEmpty
              ? EmptyStateWidget(
                  icon: Icons.people_outline,
                  title: l10n.noAttendees,
                  subtitle: '')
              : ListView.builder(
                  padding: const EdgeInsets.all(12),
                  itemCount: _attendees.items.length,
                  itemBuilder: (ctx, i) {
                    final a = _attendees.items[i];
                    final user = a['user'] as Map<String, dynamic>?;
                    final title = a['guest_name']?.toString().isNotEmpty == true
                        ? a['guest_name'] as String
                        : (user?['username']?.toString() ??
                            '${l10n.userId}: ${a['user_id'] ?? '-'}');
                    final subtitle = [
                      a['status']?.toString() ?? '',
                      if (a['is_hidden'] == true) l10n.hidden,
                      if (a['guest_email'] != null) a['guest_email'] as String,
                      if (a['guest_phone'] != null) a['guest_phone'] as String,
                    ].where((s) => s.isNotEmpty).join(' · ');
                    return Card(
                      margin: const EdgeInsets.only(bottom: 8),
                      child: ListTile(
                        title: Text(title,
                            style: const TextStyle(fontWeight: FontWeight.w600)),
                        subtitle: Text(subtitle),
                        trailing: Row(
                          mainAxisSize: MainAxisSize.min,
                          children: [
                            if (a['status'] != 'attended' && a['id'] != null)
                              IconButton(
                                icon: const Icon(Icons.login_outlined, size: 20),
                                tooltip: l10n.checkIn,
                                onPressed: () => _checkIn(a['id'] as int),
                              ),
                            IconButton(
                              icon: const Icon(Icons.qr_code_2_outlined, size: 20),
                              tooltip: l10n.ticketCode,
                              onPressed: () => _showTicketCode(a),
                            ),
                            IconButton(
                              icon: const Icon(Icons.edit_outlined, size: 20),
                              tooltip: l10n.edit,
                              onPressed: () => _editAttendee(a),
                            ),
                            IconButton(
                              icon: const Icon(Icons.delete_outline, size: 20),
                              tooltip: l10n.delete,
                              onPressed: () => _deleteAttendee(a['id'] as int),
                            ),
                          ],
                        ),
                      ),
                    );
                  },
                ),
        ),
      ],
    );
  }
}

/// Diálogo para asignar un usuario de plataforma como VIP.
class _VipAssignDialog extends StatefulWidget {
  const _VipAssignDialog();

  @override
  State<_VipAssignDialog> createState() => _VipAssignDialogState();
}

class _VipAssignDialogState extends State<_VipAssignDialog> {
  final _userIdCtl = TextEditingController();
  final _seatIdCtl = TextEditingController();
  final _ticketTypeIdCtl = TextEditingController();
  bool _isHidden = false;

  @override
  void dispose() {
    _userIdCtl.dispose();
    _seatIdCtl.dispose();
    _ticketTypeIdCtl.dispose();
    super.dispose();
  }

  void _submit() {
    final l10n = AppLocalizations.of(context)!;
    final userId = int.tryParse(_userIdCtl.text.trim());
    final seatId = int.tryParse(_seatIdCtl.text.trim());
    final ticketTypeId = int.tryParse(_ticketTypeIdCtl.text.trim());
    if (userId == null) {
      showAppSnack(context, l10n.errorFor(const FormatException('Invalid user id')));
      return;
    }
    Navigator.pop(context, {
      'user_id': userId,
      'seat_id': seatId,
      'ticket_type_id': ticketTypeId,
      'is_hidden': _isHidden,
    });
  }

  @override
  Widget build(BuildContext context) {
    final l10n = AppLocalizations.of(context)!;
    return AlertDialog(
      title: Text(l10n.assignVip),
      content: SingleChildScrollView(
        child: Column(mainAxisSize: MainAxisSize.min, children: [
          SemanticTextField(
              controller: _userIdCtl,
              label: l10n.userId,
              semanticLabel: l10n.userId,
              keyboardType: TextInputType.number),
          const SizedBox(height: 8),
          SemanticTextField(
              controller: _seatIdCtl,
              label: l10n.seatId,
              semanticLabel: l10n.seatId,
              keyboardType: TextInputType.number),
          const SizedBox(height: 8),
          SemanticTextField(
              controller: _ticketTypeIdCtl,
              label: l10n.ticketTypeId,
              semanticLabel: l10n.ticketTypeId,
              keyboardType: TextInputType.number),
          SwitchListTile(
            contentPadding: EdgeInsets.zero,
            title: Text(l10n.hidden),
            value: _isHidden,
            onChanged: (v) => setState(() => _isHidden = v),
          ),
        ]),
      ),
      actions: [
        TextButton(
            onPressed: () => Navigator.pop(context), child: Text(l10n.cancel)),
        FilledButton(onPressed: _submit, child: Text(l10n.save)),
      ],
    );
  }
}

/// Diálogo para dar de alta un invitado manual con datos de contacto.
class _GuestCreateDialog extends StatefulWidget {
  const _GuestCreateDialog();

  @override
  State<_GuestCreateDialog> createState() => _GuestCreateDialogState();
}

class _GuestCreateDialogState extends State<_GuestCreateDialog> {
  final _nameCtl = TextEditingController();
  final _emailCtl = TextEditingController();
  final _phoneCtl = TextEditingController();
  final _seatIdCtl = TextEditingController();
  final _ticketTypeIdCtl = TextEditingController();
  bool _isHidden = false;

  @override
  void dispose() {
    _nameCtl.dispose();
    _emailCtl.dispose();
    _phoneCtl.dispose();
    _seatIdCtl.dispose();
    _ticketTypeIdCtl.dispose();
    super.dispose();
  }

  void _submit() {
    final l10n = AppLocalizations.of(context)!;
    final name = _nameCtl.text.trim();
    if (name.isEmpty) {
      showAppSnack(context, l10n.errorFor(const FormatException('Guest name required')));
      return;
    }
    Navigator.pop(context, {
      'is_guest': true,
      'guest_name': name,
      'guest_email': _emailCtl.text.trim().isEmpty ? null : _emailCtl.text.trim(),
      'guest_phone': _phoneCtl.text.trim().isEmpty ? null : _phoneCtl.text.trim(),
      'seat_id': int.tryParse(_seatIdCtl.text.trim()),
      'ticket_type_id': int.tryParse(_ticketTypeIdCtl.text.trim()),
      'is_hidden': _isHidden,
    });
  }

  @override
  Widget build(BuildContext context) {
    final l10n = AppLocalizations.of(context)!;
    return AlertDialog(
      title: Text(l10n.addGuest),
      content: SingleChildScrollView(
        child: Column(mainAxisSize: MainAxisSize.min, children: [
          SemanticTextField(
              controller: _nameCtl,
              label: l10n.guestName,
              semanticLabel: l10n.guestName),
          const SizedBox(height: 8),
          SemanticTextField(
              controller: _emailCtl,
              label: l10n.email,
              semanticLabel: l10n.email,
              keyboardType: TextInputType.emailAddress),
          const SizedBox(height: 8),
          SemanticTextField(
              controller: _phoneCtl,
              label: l10n.phone,
              semanticLabel: l10n.phone,
              keyboardType: TextInputType.phone),
          const SizedBox(height: 8),
          SemanticTextField(
              controller: _seatIdCtl,
              label: l10n.seatId,
              semanticLabel: l10n.seatId,
              keyboardType: TextInputType.number),
          const SizedBox(height: 8),
          SemanticTextField(
              controller: _ticketTypeIdCtl,
              label: l10n.ticketTypeId,
              semanticLabel: l10n.ticketTypeId,
              keyboardType: TextInputType.number),
          SwitchListTile(
            contentPadding: EdgeInsets.zero,
            title: Text(l10n.hidden),
            value: _isHidden,
            onChanged: (v) => setState(() => _isHidden = v),
          ),
        ]),
      ),
      actions: [
        TextButton(
            onPressed: () => Navigator.pop(context), child: Text(l10n.cancel)),
        FilledButton(onPressed: _submit, child: Text(l10n.save)),
      ],
    );
  }
}

/// Diálogo de edición de un asistente.
class _AttendeeEditDialog extends StatefulWidget {
  final Map<String, dynamic> attendee;

  const _AttendeeEditDialog({required this.attendee});

  @override
  State<_AttendeeEditDialog> createState() => _AttendeeEditDialogState();
}

class _AttendeeEditDialogState extends State<_AttendeeEditDialog> {
  late final TextEditingController _nameCtl;
  late final TextEditingController _emailCtl;
  late final TextEditingController _phoneCtl;
  late final TextEditingController _notesCtl;
  late String? _status;
  late bool _isHidden;

  @override
  void initState() {
    super.initState();
    final a = widget.attendee;
    _nameCtl = TextEditingController(text: a['guest_name']?.toString() ?? '');
    _emailCtl = TextEditingController(text: a['guest_email']?.toString() ?? '');
    _phoneCtl = TextEditingController(text: a['guest_phone']?.toString() ?? '');
    _notesCtl = TextEditingController(text: a['notes']?.toString() ?? '');
    _status = a['status']?.toString();
    _isHidden = a['is_hidden'] == true;
  }

  @override
  void dispose() {
    _nameCtl.dispose();
    _emailCtl.dispose();
    _phoneCtl.dispose();
    _notesCtl.dispose();
    super.dispose();
  }

  void _submit() {
    Navigator.pop(context, {
      'status': _status,
      'guest_name': _nameCtl.text.trim().isEmpty ? null : _nameCtl.text.trim(),
      'guest_email': _emailCtl.text.trim().isEmpty ? null : _emailCtl.text.trim(),
      'guest_phone': _phoneCtl.text.trim().isEmpty ? null : _phoneCtl.text.trim(),
      'notes': _notesCtl.text.trim().isEmpty ? null : _notesCtl.text.trim(),
      'is_hidden': _isHidden,
    });
  }

  @override
  Widget build(BuildContext context) {
    final l10n = AppLocalizations.of(context)!;
    return AlertDialog(
      title: Text(l10n.edit),
      content: SingleChildScrollView(
        child: Column(mainAxisSize: MainAxisSize.min, children: [
          DropdownButtonFormField<String?>(
            initialValue: _status,
            decoration: InputDecoration(labelText: l10n.status),
            items: [
              for (final status in ['registered', 'attended', 'no_show', 'cancelled'])
                DropdownMenuItem<String?>(value: status, child: Text(status)),
            ],
            onChanged: (v) => setState(() => _status = v),
          ),
          const SizedBox(height: 8),
          SemanticTextField(
              controller: _nameCtl,
              label: l10n.guestName,
              semanticLabel: l10n.guestName),
          const SizedBox(height: 8),
          SemanticTextField(
              controller: _emailCtl,
              label: l10n.email,
              semanticLabel: l10n.email,
              keyboardType: TextInputType.emailAddress),
          const SizedBox(height: 8),
          SemanticTextField(
              controller: _phoneCtl,
              label: l10n.phone,
              semanticLabel: l10n.phone,
              keyboardType: TextInputType.phone),
          const SizedBox(height: 8),
          SemanticTextField(
              controller: _notesCtl,
              label: l10n.notes,
              semanticLabel: l10n.notes,
              maxLines: 2),
          SwitchListTile(
            contentPadding: EdgeInsets.zero,
            title: Text(l10n.hidden),
            value: _isHidden,
            onChanged: (v) => setState(() => _isHidden = v),
          ),
        ]),
      ),
      actions: [
        TextButton(
            onPressed: () => Navigator.pop(context), child: Text(l10n.cancel)),
        FilledButton(onPressed: _submit, child: Text(l10n.save)),
      ],
    );
  }
}

/// Muestra el código opaco de entrada y permite copiarlo.
class _TicketCodeDialog extends StatelessWidget {
  final String code;

  const _TicketCodeDialog({required this.code});

  @override
  Widget build(BuildContext context) {
    final l10n = AppLocalizations.of(context)!;
    return AlertDialog(
      title: Text(l10n.ticketCode),
      content: SelectableText(code,
          style: const TextStyle(fontFamily: 'monospace', fontSize: 16)),
      actions: [
        TextButton(onPressed: () => Navigator.pop(context), child: Text(l10n.cancel)),
        FilledButton.icon(
          onPressed: () {
            Clipboard.setData(ClipboardData(text: code));
            Navigator.pop(context);
            showAppSnack(context, l10n.saved);
          },
          icon: const Icon(Icons.copy_outlined, size: 18),
          label: Text(l10n.copyCode),
        ),
      ],
    );
  }
}

/// Solicita un código de entrada para validarlo en puerta.
class _CodeCheckInDialog extends StatefulWidget {
  const _CodeCheckInDialog();

  @override
  State<_CodeCheckInDialog> createState() => _CodeCheckInDialogState();
}

class _CodeCheckInDialogState extends State<_CodeCheckInDialog> {
  final _codeCtl = TextEditingController();

  @override
  void dispose() {
    _codeCtl.dispose();
    super.dispose();
  }

  @override
  Widget build(BuildContext context) {
    final l10n = AppLocalizations.of(context)!;
    return AlertDialog(
      title: Text(l10n.checkInByCode),
      content: SemanticTextField(
        controller: _codeCtl,
        label: l10n.ticketCode,
        semanticLabel: l10n.ticketCode,
        textInputAction: TextInputAction.done,
        onSubmitted: (value) {
          if (value.trim().isNotEmpty) Navigator.pop(context, value.trim());
        },
      ),
      actions: [
        TextButton(onPressed: () => Navigator.pop(context), child: Text(l10n.cancel)),
        FilledButton(
          onPressed: () {
            final code = _codeCtl.text.trim();
            if (code.isNotEmpty) Navigator.pop(context, code);
          },
          child: Text(l10n.checkIn),
        ),
      ],
    );
  }
}
