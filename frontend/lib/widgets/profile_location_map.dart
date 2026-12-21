import 'package:flutter_map/flutter_map.dart';
import 'package:latlong2/latlong.dart';
import 'package:material_ui/material_ui.dart';

/// Mapa de solo lectura con un marcador y un botón para abrir la ruta en mapas.
class ProfileLocationMap extends StatelessWidget {
  final double latitude;
  final double longitude;
  final String label;
  final void Function(double lat, double lng, String label) onOpenInMaps;
  final String openLabel;
  final double height;

  const ProfileLocationMap({
    super.key,
    required this.latitude,
    required this.longitude,
    required this.label,
    required this.onOpenInMaps,
    required this.openLabel,
    this.height = 200,
  });

  @override
  Widget build(BuildContext context) {
    final colorScheme = Theme.of(context).colorScheme;
    return SizedBox(
      height: height,
      child: ClipRRect(
        borderRadius: BorderRadius.circular(12),
        child: Stack(
          children: [
            FlutterMap(
              options: MapOptions(
                initialCenter: LatLng(latitude, longitude),
                initialZoom: 13,
                interactionOptions: const InteractionOptions(flags: InteractiveFlag.all),
              ),
              children: [
                TileLayer(
                  urlTemplate: 'https://tile.openstreetmap.org/{z}/{x}/{y}.png',
                  userAgentPackageName: 'com.clakettes.app',
                ),
                MarkerLayer(
                  markers: [
                    Marker(
                      point: LatLng(latitude, longitude),
                      width: 80,
                      height: 80,
                      child: Icon(Icons.place, color: colorScheme.primary, size: 40),
                    ),
                  ],
                ),
              ],
            ),
            Positioned(
              top: 8,
              right: 8,
              child: Material(
                color: colorScheme.surfaceContainerHighest,
                borderRadius: BorderRadius.circular(24),
                elevation: 4,
                child: Tooltip(
                  message: openLabel,
                  child: InkWell(
                    borderRadius: BorderRadius.circular(24),
                    onTap: () => onOpenInMaps(latitude, longitude, label),
                    child: Padding(
                      padding: const EdgeInsets.all(10),
                      child: Icon(Icons.directions, color: colorScheme.primary, size: 22),
                    ),
                  ),
                ),
              ),
            ),
          ],
        ),
      ),
    );
  }
}
