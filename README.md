# sc-heerenveen-forum
Het forum over sc Heerenveen – sinds 1998.

Het forum draait op [Flarum](https://flarum.org/) 2 (`2.0.2`) op [forum.heerenveen.org](https://forum.heerenveen.org/). Deze repository bevat de code ervan, overgenomen van de productieserver. De eerste commit is het schone Flarum-skelet `v2.0.0-rc.8`; elke commit daarna voegt één wijziging van productie toe.

## Structuur

### Bron: staat in deze repository

| Pad | Wat |
| --- | --- |
| `composer.json`, `composer.lock` | De Flarum-pakketten en extensies, met de exacte versies van productie |
| `extend.php` | Voegt `assets/css/custom.css` toe aan het forum |
| `site.php` | Paden van de installatie; de webroot is `public_html/`, niet `public/` zoals in het skelet |
| `flarum` | Het consolescript (`php flarum …`) |
| `assets/css/custom.css` | Eigen CSS |
| `public_html/index.php`, `public_html/.htaccess` | Ingang van de website, ongewijzigd uit het skelet |
| `public_html/favicon*`, `apple-touch-icon.png`, `android-chrome-*.png`, `site.webmanifest` | Favicons en webmanifest |
| `public_html/assets/styling/` | Lettertypen en headerafbeeldingen die de eigen opmaak in de database laadt |
| `public_html/smilies/` | Smilies |
| `storage/*/.gitignore`, `public_html/assets/avatars/.gitignore` | Lege bestanden die de mappen bewaren, zoals in het Flarum-skelet |

### Gemaakt door Composer of Flarum: staat niet in de repository

- `vendor/`: de pakketten, door `composer install`.
- `storage/`: cache, sessies, logs en andere bestanden die Flarum tijdens het draaien schrijft.
- `public_html/assets/` (behalve `styling/`): de gecompileerde JavaScript en CSS, de lettertypen van Font Awesome en de uploads (`avatars/`, `files/` en het logo).

### Alleen op de server

- `config.php`: de databasegegevens en de url van het forum. Het staat nooit in de repository.
- De database. Daarin staan naast de berichten en leden ook instellingen die het uiterlijk bepalen, waaronder `custom_header` (de header met de titel en "sinds 1998") en `custom_less` (de eigen opmaak, die onder meer de lettertypen uit `/assets/styling/fonts/` laadt). Een momentopname van die instellingen staat in [`data/settings/`](data/settings/), zie [Instellingen uit de database](#instellingen-uit-de-database).
- De uploads in `public_html/assets/`. Die moeten in de back-up.

Een werkend forum heeft dus naast deze repository ook `config.php` en de database nodig.

## Installeren

Nodig: PHP 8.4 en Composer 2. Installeer de pakketten met de versies uit `composer.lock`:

```bash
composer install --no-dev
```

Zonder PHP op je computer kan het ook met Docker:

```bash
docker run --rm -v "$PWD":/app -w /app composer:2 install --no-dev
```

Het image `composer:2` gebruikt de nieuwste PHP (nu 8.5), productie draait 8.4. Voor het installeren van de pakketten maakt dat niet uit.

Werk `composer.lock` alleen bij met een bewuste update, zodat productie dezelfde versies houdt.

## Updates

Dependabot stelt elke maandag updates voor ([`.github/dependabot.yml`](.github/dependabot.yml)). De kleine updates en patches van Flarum en de extensies komen samen in één pull request, en de beveiligingsupdates ook. Een grote update krijgt een eigen pull request. Een nieuwe versie wacht drie dagen voordat Dependabot hem voorstelt; een beveiligingsupdate wacht niet.

Composer kiest alleen stabiele versies (`"minimum-stability": "stable"` in `composer.json`), zodat een update of Dependabot geen bèta van een volgende Flarum-versie binnenhaalt. De enige uitzondering is `fof/gamification`, dat nog geen stabiele versie voor Flarum 2 heeft en daarom als `^2.0@beta` is vereist. Heeft een nieuwe extensie alleen een voorlopige versie, geef die dan net zo'n eigen uitzondering.

Er is nog geen CI. Draai vóór het mergen van een update de tests en probeer de update uit.

## Instellingen uit de database

Wat in het beheerpaneel is ingesteld, staat in de database: welke extensies aanstaan, het uiterlijk, de instellingen van Flarum en de extensies, de groepen en rechten, de tags en de rangen. [`data/settings/`](data/settings/) is daar een momentopname van, met een samenvatting van wat afwijkt van een schone installatie.

Het is een momentopname: deze bestanden veranderen het forum niet, en een wijziging in het beheerpaneel staat hier pas na een nieuwe export. Exporteer opnieuw met:

```bash
python3 tools/export-settings.py --ssh <gebruiker>@<server> --port <poort> --forum <map met config.php>
```

Met `--identity <sleutel>` kies je de SSH-sleutel. Het script stuurt `tools/settings/export.php` via SSH naar PHP, zonder een bestand op de server te zetten. Dat leest alleen, en filtert op de server: een waarde komt alleen mee als de instelling in `tools/settings/allowlist.txt` staat. Zet daar nooit wachtwoorden, sleutels, e-mailadressen, mailservergegevens of antispamregels op. `git diff` laat daarna zien wat er sinds de vorige export is veranderd; werk de samenvatting in `data/settings/README.md` dan bij.

De standaardwaarden in `tools/settings/defaults.json` komen uit een schone installatie van `composer.lock`. Hoe je die opnieuw maakt, staat in `tools/settings/defaults.php`.

## Besluiten

In [`docs/adr/`](docs/adr/) staan de besluiten over de opzet:

- [0001: deployen](docs/adr/0001-deployment.md): GitHub Actions deployt over SSH. Die deploy-workflow bestaat nog niet.

## Tests

```bash
python3 -m unittest discover -s tests
```

De tests van de export draaien PHP 8.4 in Docker, of met de lokale `php` als Docker er niet is. Zonder allebei worden ze overgeslagen.

## Licenties

De code van deze repository valt onder de MIT-licentie in [LICENSE](LICENSE). Die geldt niet voor de lettertypen, afbeeldingen en smilies in `public_html/`:

- De lettertypen DM Sans en Bebas Neue vallen onder de SIL Open Font License 1.1: [licenses/OFL-dm-sans.txt](licenses/OFL-dm-sans.txt) en [licenses/OFL-bebas-neue.txt](licenses/OFL-bebas-neue.txt).
- De bestanden uit het Flarum-skelet vallen onder de MIT-licentie van de Flarum Foundation: [licenses/MIT-flarum-skeleton.txt](licenses/MIT-flarum-skeleton.txt).
- Voor de favicons, de headerafbeeldingen en de smilies is geen licentie vastgelegd.
