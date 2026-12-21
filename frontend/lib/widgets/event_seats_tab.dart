import 'package:material_ui/material_ui.dart';

import '../l10n/app_localizations.dart';
import '../models/event_model.dart';
import 'empty_state_widget.dart';
import 'seat_map_widget.dart';

/// Pestaña de asientos con mapa, selección y banner de reserva del usuario.
class EventSeatsTab extends StatelessWidget {
  final List<EventSeat> seats;
  final Set<int> selectedSeatIds;
  final EventReservation? myReservation;
  final bool showSeatMap;
  final ValueChanged<EventSeat> onSeatTap;
  final VoidCallback onGenerateSeats;
  final VoidCallback onClearSelection;
  final VoidCallback onCreateReservation;
  final VoidCallback onConfirmReservation;
  final VoidCallback onCancelReservation;
  final AppLocalizations l10n;

  const EventSeatsTab({
    super.key,
    required this.seats,
    required this.selectedSeatIds,
    required this.myReservation,
    required this.showSeatMap,
    required this.onSeatTap,
    required this.onGenerateSeats,
    required this.onClearSelection,
    required this.onCreateReservation,
    required this.onConfirmReservation,
    required this.onCancelReservation,
    required this.l10n,
  });

  Widget _reservationBanner(ColorScheme cs) {
    final r = myReservation!;
    final isPending = r.status == 'pending';
    final isConfirmed = r.status == 'confirmed';
    return Container(
      width: double.infinity,
      padding: const EdgeInsets.symmetric(horizontal: 16, vertical: 8),
      color: isConfirmed ? cs.primaryContainer.withValues(alpha: 0.3) : cs.tertiaryContainer.withValues(alpha: 0.3),
      child: Row(
        children: [
          Icon(isConfirmed ? Icons.check_circle : Icons.pending, size: 20, color: isConfirmed ? cs.primary : cs.tertiary),
          const SizedBox(width: 8),
          Expanded(
            child: Text(
              isConfirmed ? l10n.reservationConfirmed : l10n.reservationPending,
              style: TextStyle(fontWeight: FontWeight.w600, color: isConfirmed ? cs.primary : cs.tertiary),
            ),
          ),
          if (isPending)
            FilledButton.tonalIcon(
              onPressed: onConfirmReservation,
              icon: const Icon(Icons.check, size: 16),
              label: Text(l10n.confirm),
              style: FilledButton.styleFrom(visualDensity: VisualDensity.compact),
            ),
          const SizedBox(width: 4),
          TextButton.icon(
            onPressed: onCancelReservation,
            icon: const Icon(Icons.close, size: 16),
            label: Text(l10n.cancel),
            style: TextButton.styleFrom(visualDensity: VisualDensity.compact),
          ),
        ],
      ),
    );
  }

  @override
  Widget build(BuildContext context) {
    final cs = Theme.of(context).colorScheme;
    return Column(
      children: [
        if (showSeatMap) ...[
          if (myReservation != null) _reservationBanner(cs),
          Padding(
            padding: const EdgeInsets.symmetric(horizontal: 16, vertical: 8),
            child: Row(
              children: [
                FilledButton.tonalIcon(
                  onPressed: onGenerateSeats,
                  icon: const Icon(Icons.add, size: 18),
                  label: Text(l10n.generateSeats),
                ),
                const SizedBox(width: 8),
                if (selectedSeatIds.isNotEmpty)
                  FilledButton.tonalIcon(
                    onPressed: onClearSelection,
                    icon: const Icon(Icons.clear, size: 18),
                    label: Text('${l10n.clear} (${selectedSeatIds.length})'),
                  ),
                const Spacer(),
                if (myReservation == null && selectedSeatIds.isNotEmpty)
                  FilledButton.icon(
                    onPressed: onCreateReservation,
                    icon: const Icon(Icons.book_online, size: 18),
                    label: Text(l10n.reserveCount(selectedSeatIds.length)),
                  ),
              ],
            ),
          ),
          Expanded(
            child: SeatMapWidget(
              seats: seats,
              selectedSeatIds: selectedSeatIds,
              onSeatTap: onSeatTap,
            ),
          ),
        ] else
          Expanded(
            child: EmptyStateWidget(
              icon: Icons.event_seat_outlined,
              title: l10n.seatMapDisabled,
              subtitle: l10n.enableSeatMapHint,
            ),
          ),
      ],
    );
  }
}
