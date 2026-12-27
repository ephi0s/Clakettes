# Kode-iruzkinen araua

Gida honek Clakettes-en kodea nola iruzkindu definitzen du. Helburua mantentzea da: beste norbaitek (edo zuk hilabete batzuen buruan) asmoa, kontratuak eta arriskuak uler ditzan, diff batetik ondorioztatu beharrik gabe.

## Hizkuntzak

Plataformako hizkuntza guztietan daude dokumentu komunak. Gaztelania (kanariarra) da kanonikoa:
[ES](../es/COMENTARIOS.md) · [EN](../en/COMENTARIOS.md) · [FR](../fr/COMENTARIOS.md) · [DE](../de/COMENTARIOS.md) · [IT](../it/COMENTARIOS.md) · [CA](../ca/COMENTARIOS.md) · [EU](COMENTARIOS.md) · [GL](../gl/COMENTARIOS.md) · [OC](../oc/COMENTARIOS.md)

## Printzipioak

- **Iruzkinak mantentze-lanerako dira.** Ez dira apaingarri, ez lerroko betekizun formal.
- **Hizkuntza bakarra: gaztelania.** Kodeak, izenek eta APIek beren konbentzio teknikoak jarraitzen dituzte; azalpen-iruzkinak gaztelaniaz idazten dira.
- **Iruzkindu zergatia, ez ageriko zer den.** Kodeak berak esaten badu, iruzkina soberan dago.
- **Iruzkin zehatz bat hobe da hainbat lauso baino.** Zaharkitutako iruzkin bat bat ere ez izatea baino okerragoa da.
- **Ez iruzkindu kode hilik.** Jada erabiltzen ez bada, ezabatu; git historioak gordetzen du.

## Noiz iruzkindu

Iruzkindu informazioa kodea irakurrita agerikoa ez denean:

- **Asmoa edo negozio-araua:** zergatik dagoen adar, muga edo salbuespen hau.
- **Kontratuak eta aldaezinak:** funtzio batek zer espero duen, zer bermatzen duen eta zer ez den hautsi behar.
- **Segurtasuna eta pribatutasuna:** balidazioak, ezabaketa/redakzioa, konfiantza-mugak, token/sekretuen kudeaketa.
- **Konkorretzia eta albo-ondorioak:** ilarak, saiakerak, idempotentzia, transakzioak, lasterketa-baldintzak.
- **Bateragarritasuna eta erabaki teknikoak:** workaround-ak, kanpo-formatuak (RFC, OAuth, ICS), SQLite/MariaDB mugak, Flutter/Hive portaera.
- **Benetako zain dagoen lana:** soilik gauzatzeko modukoa denean (`TODO:` testuinguru zehatzarekin); saihestu ohar lausoak.

## Noiz ez iruzkindu

- Aldagai, funtzio edo test baten izenak jada adierazten duena.
- Sinadura soilik errepikatzen duten parametro eta itzulera agerikoak.
- "Eraikitzailea", "getter" edo "erabiltzailea itzultzen du" bezalako goiburu generikoak.
- Babeskopia gisa gordetako kode iruzkindua.
- Sortutako fitxategiak (`*.g.dart`, build_runner irteera): ez editatu eskuz.

## Estiloa geruzaren arabera

### Python (backend)

- Erabili `"""..."""` docstring-ak modulu, zerbitzu eta funtzio publikoetan, kontratua edo testuingurua ematen dutenean.
- Erabili `#` tokiko erabaki ez-ageriko baterako (lerro bat edo gutxi).
- Hobetsi docstring laburrak: lehen lerroa helburuarekin; xehetasuna soilik aldaezin, albo-ondorio edo kanpo-formatuetan.
- Ez itzuli sinbolo-izenak, endpoint-ak, JSON eremuak edo RFC/protokolo terminoak.

Adibide ona:

```python
def build_event_ics(event):
    """Genera el ICS de un evento.

    DTSTAMP usa la marca de creación almacenada; URL solo se emite si la base
    pública es absoluta (RFC 5545).
    """
```

Saihestu beharrekoa:

```python
# incrementa i
i += 1
```

### Dart / Flutter (frontend)

- Erabili `///` widget, zerbitzu eta metodo publikoak dokumentatzeko, haien erabilera agerikoa ez denean.
- Erabili `//` tokiko erabaki puntual baterako.
- Widget-etan dokumentatu helburua, ikusgai dauden aurrebaldintzak eta portaera garrantzitsua (adibidez, ekintza bat noiz desgaitzen den edo datuak nondik datozen).
- Mantendu azken modelo/zerbitzuetan erabilitako estiloa: laburra, gaztelaniaz, kontratura bideratua.

Adibide ona:

```dart
/// Resuelve una URL de medios: las absolutas se devuelven tal cual y las rutas
/// relativas del servidor (/uploads/...) se completan con el nodo activo.
String resolveMediaUrl(String value) { ... }
```

## Mantentzea

- Kodea aldatzean, berrikusi inguruko iruzkinak: portaera aldatzen bada, iruzkina ere bai.
- Iruzkin batek izen txar bat soilik konpentsatzen badu, berrizendatu iruzkindu aurretik.
- Berrikuspenetan, lehenetsi iruzkin engainagarriak zuzentzea berriak gehitzeari.
- Agenteentzako politika laburtua hemen dago: [../../AGENTS.md](../../AGENTS.md).

## Ikus, halaber

- [DESARROLLO.md](DESARROLLO.md): kode-aldaketen konbentzioa
- [ARQUITECTURA.md](ARQUITECTURA.md): geruza eta fluxuen testuingurua
- [README.md](README.md): dokumentazioaren aurkibidea
