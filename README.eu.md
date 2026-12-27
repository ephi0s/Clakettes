# Clakettes

Zine-jaialdiak urte osoan bizi diren plataforma: deialdiak, laburrak, ekipoak, egoitzak eta publikoa leku berean.

[![Licencia MIT](https://img.shields.io/badge/Licencia-MIT-green)](LICENSE)
[![Flutter](https://img.shields.io/badge/Frontend-Flutter-blue)](https://flutter.dev/)
[![FastAPI](https://img.shields.io/badge/Backend-FastAPI-green)](https://fastapi.tiangolo.com/)
[![WCAG](https://img.shields.io/badge/Accessibility-WCAG%202.1-success)](https://www.w3.org/WAI/WCAG21/quickref/)
[![i18n](https://img.shields.io/badge/i18n-9%20idiomas-blue)](frontend/assets/l10n/)

[ES](README.md) · [EN](README.en.md) · [FR](README.fr.md) · [DE](README.de.md) · [IT](README.it.md) · [CA](README.ca.md) · [EU](README.eu.md) · [GL](README.gl.md) · [OC](README.oc.md)

Web-ean, Android-en, iOS-en eta escritorioan funtzionatzen du (Windows, macOS, Linux), hizkuntza guztietan eta konexiorik gabe ere.

---

## Norentzat da?

- **Jaialdiak**: argitaratu zure jaialdia, ireki deialdiak, jaso laburrak, antolatu batzordeak eta epaimahaiak, kudeatu egoitzak eta komunikatu zure palmaresa.
- **Zineko profesionalak**: sortu zure profila (zuzendaritza, interpretazioa, soinua, gidoia, muntaia, jantziak eta gehiago), erakutsi zure palmaresa eta konektatu jaialdi eta ekipoekin.
- **Ekipo express-ak**: koordinatu zure errodaje-taldea, geolokalizatu parte-hartzaileak eta aurkeztu zure laburra express lehiaketetara.
- **Publikoa**: deskubritu jaialdiak, jarraitu laburrak eta kontaktatu komunitatearekin.

## Zer egin dezakezu

- **Jaialdiak eta deialdiak**: jaialdi bakoitzak hainbat deialdi ireki izan ditzake bere arau eta izen-emate inprimakiekin.
- **Laburrak**: igo laburmetraiak, lotu deialdi eta errodaje-kokapenetara.
- **Palmares-dun profilak**: plataformako jaialdiei lotutako edo kanpo-estekazko palmaresa, eremuz eremuko pribatutasun-kontrolarekin.
- **Txata**: mezu zuzenak eta talde/kanalekoak jaialdiko, muturretik muturrerako zifraketarekin.
- **Mapak**: egoitzak eta errodaje-kokapenak mapa interaktiboetan, zure mapa-app gogokoenean irekitzeko aukerarekin.
- **Konexiorik gabe**: app-ak offline funtzionatzen jarraitzen du, nodo bakoitzaren jatorria cachean gordetzen du eta zure aldaketak sinkronizatzen ditu konexioa berreskuratzean.
- **Federazioa**: konfiantzazko nodoak mTLSrekin, identitate-portabilitatea, nodoen arteko txata eta gertaerak, moderazioa, metrikak eta erresilientzia.
- **Zure hizkuntzan**: gaztelania, ingelesa, frantsesa, alemana, italiera, katalana, euskara, galegoa eta okzitaniera, sistemaren locale-aren detekzio automatikoarekin.

## Baldintzak eta abiaraztea

### Gutxieneko baldintzak

- Python 3.12+
- Flutter SDK >= 3.0.0 eta < 4.0.0
- Git
- Docker eta Docker Compose hedapen/ingurune produktiborako
- Web-erako euskarri-dun nabigatzailea (gomendatua Chrome/Brave)

### Hasiera azkarra

PowerShell-en:

```powershell
./start.ps1 --dev
```

Linux/macOS-en:

```bash
./start.sh --dev
```

Honek backend-a `http://localhost:8000`-n eta app-a modu lokalean altxatzen ditu; API-k Swagger/OpenAPI erakusten du `/docs`-en. Bi zatietako edozein desaktibatu dezakezu `--no-backend` edo `--no-frontend`-ekin.

## Ingurune-aldagaiak eta konfigurazioa

### Backend-a

Sortu edo doitu `backend/.env` gutxienez honekin:

```env
DATABASE_URL=sqlite:///./clakettes.db
SECRET_KEY=tu-secret-key
CORS_ORIGINS=https://tu-dominio.com
APP_ENV=development
PUBLIC_BASE_URL=https://tu-dominio.com
# Federazioa mTLSrekin (ekoizpena)
MTLS_REQUIRED=false
MTLS_CA_BUNDLE_PATH=
MTLS_CLIENT_CERT_PATH=
MTLS_CLIENT_KEY_PATH=
# Ordainketak (lehenetsita mock; Stripe/Redsys eskaeran)
PAYMENTS_PROVIDER=mock
```

Ingurune produktiborako MariaDB erabiltzen da; script-ek eta hedapen-dokumentazioak Docker-ekin kudeatzen dute.

### Frontend-a

App-ak backend-a URL bidez berrerabiltzen du, normalean `--dart-define`-ekin:

```bash
flutter run --dart-define=BACKEND_URL=http://localhost:8000
```

Proiektuaren abiarazte automatikoak hau jada konfiguratzen du `start.*` erabiltzean.

## Proiektuaren dokumentazioa

Dokumentazio-mapa [docs/eu/README.md](docs/eu/README.md)-n dago. Sarrera onena da erabiltzaile-mota bakoitzerako:

- [docs/eu/USO.md](docs/eu/USO.md): abiaraztea, operazioa, ingurunea eta eguneroko erabilera
- [docs/eu/ADMINISTRACION.md](docs/eu/ADMINISTRACION.md): Kontak, kontuak eta hedapena
- [docs/eu/INFRAESTRUCTURA.md](docs/eu/INFRAESTRUCTURA.md): Docker, portuak, CI eta azpiegitura
- [docs/eu/SEGURIDAD.md](docs/eu/SEGURIDAD.md): Token-ak, politika eskakunak eta produktuen zerrenda
- [docs/eu/ARQUITECTURA.md](docs/eu/ARQUITECTURA.md): backend/frontend arkitekturna eta fluxoak
- [docs/eu/API.md](docs/eu/API.md): endpoint-en erreferentzia
- [docs/eu/DESARROLLO.md](docs/eu/DESARROLLO.md): endpoint-ak edo pantailak nola gehitu
- [docs/eu/BACKEND.md](docs/eu/BACKEND.md): Backend gida (neurmak, konfigurazioa, auth, proveek)
- [docs/eu/DATABASE.md](docs/eu/DATABASE.md): Eskema eta migrazioak
- [docs/eu/FEDERATION_PROTOCOL.md](docs/eu/FEDERATION_PROTOCOL.md): Nodoen arteko protokoloa (2tik 10erako faseak)
- [docs/eu/FEDERATION_SCHEMA.md](docs/eu/FEDERATION_SCHEMA.md): Entitate federatuen eskema eta checksum
- [docs/eu/FEDERATION_SECURITY.md](docs/eu/FEDERATION_SECURITY.md): Konfiantza, mTLS, portabilitatea eta erresilientzia
- [docs/eu/FEDERATION_CHAT_BROKER.md](docs/eu/FEDERATION_CHAT_BROKER.md): Garraio-erabakia eta inplementazio-egoera

Gainera, garapenerako eta proiektu-konbentziorako abiapuntua [AGENTS.md](AGENTS.md) da.

### Ikusi halaber

- [docs/eu/README.md](docs/eu/README.md): audientziako indize orokorra
- [docs/eu/HERRAMIENTAS.md](docs/eu/HERRAMIENTAS.md): build, test eta abiarazte komandoak
- [docs/eu/FUNCIONAL.md](docs/eu/FUNCIONAL.md): produktuaren benetako erabilera rolez
- [TASKS.md](TASKS.md): zain dagoen lan-plana (bideoa)
- [FUTURE_VIDEO_STREAMING.md](FUTURE_VIDEO_STREAMING.md): etorkizuneko ideien erregistroa (streaming)

### FAQ azkarra

- **Docker behar dut hasteko?** Ez. `start.*`-rekin tokiko abiaraztea Docker gabe funtzionatzen du; Docker ingurune produktiborako eta build erreproduzigarrietarako da.
- **Zer egin API-k erantzuten ez badu?** Egiaztatu backend-a `http://localhost:8000`-n martxan dagoela eta `/docs`-ek erantzuten duela.
- **Zer dokumentu irakurri behar dut lehenik?** Erabiltzailea bazara, [docs/eu/USO.md](docs/eu/USO.md); garatzailea bazara, [docs/eu/ARQUITECTURA.md](docs/eu/ARQUITECTURA.md).
- **Nola jakin aldaketa batek dokumentazioa eguneratzea behar duen?** Abiaraztea, API, rolak, baimenak, ingurune-aldagaiak edo eskema aldatzen badu, eguneratu dagokion dokumentazioa ere.

## Laguntzea

1. Egin fork errepositorioan.
2. Sortu adar bat (`git checkout -b feature/berri-bat`).
3. Egin commit mezu argi eta deskribatzaileekin (`feat:`, `fix:`, `docs:`, `refactor:`, `test:`, `chore:`).
4. Bultzatu adarra (`git push origin feature/berri-bat`).
5. Ireki Pull Request testuinguru, aldaketa eta balidazioarekin.

**Kalitate-konbentzioak:** [Conventional Commits](https://www.conventionalcommits.org/), `ruff check .`, `ruff format --check .`, `flutter analyze`, `pytest` eta `flutter test` ohi dira fusionatu aurretik. GitHub Actions-ek ate horiek paraleloan exekutatzen ditu eta Dependabot-ek astero PR taldekatuak irekitzen ditu: patch/minor-ak automatikoki fusionatzen dira CI berdearekin, major-ak eskuzko berrikuspenerako geratzen dira (xehetasuna [docs/eu/INFRAESTRUCTURA.md](docs/eu/INFRAESTRUCTURA.md) fitxategian).

## Lizentzia

Proiektu hau **MIT Lizentzia** pean dago. Kontsultatu [LICENSE](LICENSE).

