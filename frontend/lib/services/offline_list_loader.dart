import 'package:flutter/foundation.dart';

import 'offline_cache_service.dart';

/// Resultado de cargar una lista con respaldo de la caché offline.
class OfflineListResult<T> {
  final List<T> items;
  final bool isOffline;
  final bool hasError;

  const OfflineListResult({
    required this.items,
    required this.isOffline,
    required this.hasError,
  });
}

/// Carga una lista remota y la reconcilia con la caché offline.
///
/// Si la caché gana la reconciliación o la petición falla, devuelve la copia
/// local marcada como offline. [onConflict] avisa al usuario cuando hay datos
/// en conflicto y se muestra la versión remota.
Future<OfflineListResult<T>> loadListWithOfflineCache<T>({
  required String cacheKey,
  required Future<List<T>> Function() fetchRemote,
  required Map<String, dynamic> Function(T item) toJson,
  required T Function(Map<String, dynamic> json) fromJson,
  required String nodeOrigin,
  required void Function() onConflict,
}) async {
  final cache = OfflineCacheService.instance;

  List<T> fromCache(dynamic cached) {
    if (cached is! List) return <T>[];
    return cached
        .map((json) => fromJson(Map<String, dynamic>.from(json as Map)))
        .toList();
  }

  try {
    final remote = await fetchRemote();
    final remoteData = remote.map(toJson).toList();
    try {
      final reconciliation = cache.reconcile(cacheKey, remoteData, nodeOrigin);
      final action = reconciliation['action'] as String? ?? 'use_remote';
      if (action == 'use_local') {
        final cached = cache.get(cacheKey);
        if (cached is List && cached.isNotEmpty) {
          return OfflineListResult(
            items: fromCache(cached),
            isOffline: true,
            hasError: false,
          );
        }
      } else {
        if (action == 'conflict') onConflict();
        await cache.putWithOrigin(cacheKey, remoteData, nodeOrigin);
      }
    } catch (e) {
      debugPrint('Cache error: $e');
    }
    return OfflineListResult(items: remote, isOffline: false, hasError: false);
  } catch (e) {
    debugPrint('Error: $e');
    dynamic cached;
    try {
      cached = cache.get(cacheKey);
    } catch (cacheError) {
      debugPrint('Cache error: $cacheError');
    }
    final items = fromCache(cached);
    return OfflineListResult(
      items: items,
      isOffline: items.isNotEmpty,
      hasError: items.isEmpty,
    );
  }
}
