import 'package:material_ui/material_ui.dart';
import '../l10n/app_localizations.dart';
import '../models/payment_model.dart';
import '../services/api_service.dart';
import '../widgets/reusable_widgets.dart';

class PaymentsScreen extends StatefulWidget {
  final int? registrationId;
  final int? eventId;
  final int? reservationId;

  const PaymentsScreen({super.key, this.registrationId, this.eventId, this.reservationId});

  @override
  State<PaymentsScreen> createState() => _PaymentsScreenState();
}

class _PaymentsScreenState extends State<PaymentsScreen> {
  final ApiService _api = ApiService();
  AppLocalizations get l10n => AppLocalizations.of(context)!;
  List<Payment> _items = [];
  bool _isLoading = true;
  bool _isPaying = false;
  Object? _error;

  bool get _reservationPaid => widget.reservationId != null &&
      _items.any((p) => p.reservationId == widget.reservationId && p.isPaid);

  @override
  void initState() {
    super.initState();
    _load();
  }

  Future<void> _load() async {
    setState(() { _isLoading = true; _error = null; });
    try {
      final res = await _api.getPayments(size: 50);
      if (mounted) setState(() { _items = res.items; _isLoading = false; });
    } catch (e) {
      if (mounted) setState(() { _isLoading = false; _error = e; });
    }
  }

  Future<void> _checkout() async {
    setState(() => _isPaying = true);
    try {
      var payment = await _api.createPaymentCheckout(
        registrationId: widget.registrationId,
        eventId: widget.eventId,
        reservationId: widget.reservationId,
      );
      payment = await _api.confirmPayment(payment.id!);
      if (mounted) {
        ScaffoldMessenger.of(context).showSnackBar(
          SnackBar(
            content: Text(l10n.translate('paymentsMockResult', args: {
              'ref': payment.providerRef ?? '',
              'status': payment.status,
            })),
          ),
        );
      }
      await _load();
    } catch (e) {
      if (mounted) {
        ScaffoldMessenger.of(context).showSnackBar(
            SnackBar(content: Text('${l10n.paymentsMockFailed}: ${l10n.errorFor(e)}')));
      }
    } finally {
      if (mounted) setState(() => _isPaying = false);
    }
  }

  @override
  Widget build(BuildContext context) {
    return Scaffold(
      appBar: AppBar(title: Text(l10n.paymentsTitle)),
      body: RefreshIndicator(
        onRefresh: _load,
        child: _isLoading
            ? const Center(child: CircularProgressIndicator())
            : ListView(
                padding: const EdgeInsets.all(16),
                children: [
                  if (_reservationPaid)
                    ListTile(
                      leading: const Icon(Icons.check_circle_outline),
                      title: Text(l10n.reservationConfirmed),
                    )
                  else
                    FilledButton.icon(
                      onPressed: _isPaying ? null : _checkout,
                      icon: const Icon(Icons.payments_outlined),
                      label: Text(_isPaying
                          ? l10n.paymentsProcessing
                          : widget.reservationId != null
                              ? l10n.payReservation
                              : l10n.paymentsPayMock),
                    ),
                  const SizedBox(height: 8),
                  Text(l10n.paymentsMockHint, style: const TextStyle(fontSize: 12)),
                  const SizedBox(height: 16),
                  if (_error != null) Text(l10n.errorFor(_error!), style: const TextStyle(color: Colors.red)),
                  for (final p in _items)
                    ListTile(
                      leading: Icon(
                        p.isPaid ? Icons.check_circle : p.isFailed ? Icons.error : Icons.pending,
                      ),
                      title: Text('${p.amount.toStringAsFixed(2)} ${p.currency} · ${p.status}'),
                      subtitle: Text('${p.provider} · ${p.providerRef ?? ''}'),
                      trailing: p.isPaid
                          ? IconButton(
                              icon: const Icon(Icons.undo_rounded),
                              tooltip: l10n.paymentsRefundMock,
                              onPressed: () async {
                                final strings = l10n;
                                try {
                                  await _api.refundPayment(p.id!);
                                  await _load();
                                } catch (e) {
                                  debugPrint('Error: $e');
                                  if (context.mounted) showAppSnack(context, strings.errorFor(e));
                                }
                              },
                            )
                          : null,
                    ),
                ],
              ),
      ),
    );
  }
}
