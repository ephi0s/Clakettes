import 'package:material_ui/material_ui.dart';

import '../services/api_service.dart';

/// Galería de imágenes de un festival con indicadores de página.
class FestivalGallery extends StatefulWidget {
  final List<String> images;

  const FestivalGallery({super.key, required this.images});

  @override
  State<FestivalGallery> createState() => _FestivalGalleryState();
}

class _FestivalGalleryState extends State<FestivalGallery> {
  int _galleryIndex = 0;

  @override
  Widget build(BuildContext context) {
    final colorScheme = Theme.of(context).colorScheme;
    final images = widget.images;
    return SizedBox(
      height: 200,
      child: ClipRRect(
        borderRadius: BorderRadius.circular(12),
        child: Stack(
          children: [
            PageView.builder(
              itemCount: images.length,
              onPageChanged: (i) => setState(() => _galleryIndex = i),
              itemBuilder: (_, i) => Image.network(
                resolveMediaUrl(images[i]),
                fit: BoxFit.cover,
                gaplessPlayback: true,
                filterQuality: FilterQuality.medium,
                errorBuilder: (_, __, ___) => Center(
                  child: Icon(Icons.broken_image, size: 48, color: colorScheme.onSurfaceVariant),
                ),
              ),
            ),
            if (images.length > 1)
              Positioned(
                bottom: 8,
                left: 0,
                right: 0,
                child: Row(
                  mainAxisAlignment: MainAxisAlignment.center,
                  children: List.generate(images.length, (i) {
                    return Container(
                      margin: const EdgeInsets.symmetric(horizontal: 3),
                      width: _galleryIndex == i ? 10 : 8,
                      height: _galleryIndex == i ? 10 : 8,
                      decoration: BoxDecoration(
                        shape: BoxShape.circle,
                        color: _galleryIndex == i ? colorScheme.primary : colorScheme.onSurface.withAlpha(100),
                      ),
                    );
                  }),
                ),
              ),
          ],
        ),
      ),
    );
  }
}
