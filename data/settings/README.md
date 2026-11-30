# Instellingen uit de database

Wat in het beheerpaneel van het forum is ingesteld, staat in de database en niet in de code. Deze map is een momentopname daarvan, gemaakt met `tools/export-settings.py` op 30 november 2026. Hieronder staat wat afwijkt van een schone installatie van dezelfde `composer.lock`.

Een verschil zegt niet wie het heeft gemaakt of wanneer. Het kan van een beheerder komen, maar ook van de overstap van phpBB naar Flarum.

Deze bestanden veranderen het forum niet. Een wijziging in het beheerpaneel staat hier pas na een nieuwe export; hoe dat gaat staat in de [README](../../README.md#instellingen-uit-de-database).

## De bestanden

| Bestand | Wat |
| --- | --- |
| `settings.json` | Elke instelling uit de tabel `settings`, met de waarde, de standaardwaarde en `differs`: `true` of `false` als de standaardwaarde bekend is, anders `null` |
| `custom_header.html` | De eigen header, precies zoals in de database |
| `custom_less.less` | De eigen opmaak (LESS), precies zoals in de database |
| `groups.json` | De groepen |
| `permissions.json` | De rechten per groep, op groepsnummer |
| `tags.json` | De tags, zonder tellers |
| `ranks.json` | De rangen van `fof/gamification`; `null`, want die extensie staat uit en de tabel bestaat niet |

Een waarde staat er alleen als de instelling op de lijst in `tools/settings/allowlist.txt` staat. Van de andere instellingen staan alleen de naam, `"withheld": true` en of de waarde afwijkt van de standaard. Zo blijven wachtwoorden, sleutels, e-mailadressen, de mailserver en de antispamregels op de server. Een afgeschermde of verborgen tag staat erin zonder naam, slug en beschrijving. Er staat niets in over leden.

Er is geen eigen footer (`custom_footer`), dus ook geen bestand daarvoor.

## Wat afwijkt van een schone installatie

### Extensies

Een schone installatie zet 14 meegeleverde extensies aan. Die staan alle 14 ook op productie aan. Daarnaast staan er 10 aan:

- `flarum-audit`, `flarum-messages`, `flarum-nicknames` en `flarum-lang-dutch`
- `fof-anti-spam`, `fof-discussion-thumbnail`, `fof-ignore-users` en `fof-upload`
- `datlechin-link-preview` en `huseyinfiliz-sticky-title`

Geïnstalleerd maar uit: `flarum-gdpr`, `flarum-realtime` en `fof-gamification`.

### Uiterlijk

| Instelling | Productie | Standaard |
| --- | --- | --- |
| `custom_header` | eigen header met "sc Heerenveen Forum" en "sinds 1998", zie `custom_header.html` | niet ingesteld |
| `custom_less` | eigen lettertypen, headerafbeelding en kleuren, zie `custom_less.less` | leeg |
| `logo_path` | `logo-rbmhij1o.webp` (het bestand zelf staat niet in de repository) | niet ingesteld |
| `theme_colored_header` | `1` (gekleurde header) | `0` |
| `theme_primary_color` | `#0061ac` | `#4D698E` |
| `theme_secondary_color` | `#cadceb` | `#4D698E` |

### Forum

| Instelling | Productie | Standaard |
| --- | --- | --- |
| `forum_title` | `sc Heerenveen Forum` | `A new Flarum forum` |
| `forum_description` | `Sinds 1998` | leeg |
| `default_locale` | `nl` | `en` |
| `display_name_driver` | `nickname` (bijnamen) | `username` |
| `welcome_title` | leeg (geen welkomstbanner) | `Welcome to Flarum` |
| `welcome_message` | leeg | een Engelse welkomsttekst |
| `mail_driver` | `smtp` | `mail` |

### Extensie-instellingen

| Instelling | Productie | Standaard |
| --- | --- | --- |
| `fof-discussion-thumbnail.link_to_discussion` | `1` | `0` |
| `fof-upload.maxFileSize` | `3072` (kB) | `2048` |
| `fof-upload.generateThumbnails` | leeg (uit) | `1` |
| `fof-upload.thumbnailWebp` | leeg (uit) | `1` |
| `fof-upload.svgAnimateAllowed` | leeg (uit) | `0`, dus ook uit |
| `fof-upload.mimeTypes` | alleen afbeeldingen (jpeg, png, gif, webp, avif, bmp, tiff, svg), lokaal opgeslagen | onbekend |
| `fof-upload.seededMimePermissions` | `["images"]` | onbekend |
| `huseyinfiliz-sticky-title.mobile_scroll_direction` | `scroll_down` | `always` |

Op productie staan ook `fof-upload.addsWatermarks`, `fof-upload.awsS3UsePathStyleEndpoint`, `fof-upload.disableDownloadLogging`, `fof-upload.disableHotlinkProtection`, `fof-upload.mustResize`, `flarum-core.notify_admins_on_abandoned` en `show_advanced_settings`, alle leeg. De standaardwaarde daarvan is onbekend: een schone installatie zet ze niet.

### Achtergehouden waarden

| Instelling | Wijkt af van de standaard? |
| --- | --- |
| `mail_from` | ja (standaard `noreply@localhost`) |
| `mail_host`, `mail_port`, `mail_encryption`, `mail_username`, `mail_password`, `mail_smtp_verify_peer` | standaard onbekend: een schone installatie zet ze niet |
| `fof-anti-spam.api_key`, `fof-anti-spam.actions.moveDiscussionsToTags` | standaard onbekend: een schone installatie zet ze niet |
| `fontawesome_cdn_url`, `fontawesome_kit_url` | nee, beide leeg |

### Groepen

Gelijk aan een schone installatie: Admin, Guest, Member en Mod, met dezelfde kleuren en pictogrammen. Er zijn geen eigen of verborgen groepen.

### Rechten

Gasten (groep 2) mogen alleen het forum bekijken, zoals in een schone installatie. Er is geen recht weggehaald. Toegevoegd:

- **Leden (groep 3):** afbeeldingen uploaden (`fof-upload.upload-mime.images`).
- **Mods (groep 4):** bestanden uploaden, downloaden en delen en afbeeldingen uploaden (`fof-upload.*`); niet genegeerd kunnen worden (`notBeIgnored`); inloggegevens van leden wijzigen (`user.editCredentials`) en spammers blokkeren (`user.spamblock`); en alle rechten in de afgeschermde tag 8, van bekijken en starten tot goedkeuren en vastpinnen.

De beheerders (groep 1) mogen alles en staan daarom niet in `permissions.json`.

### Tags

Een schone installatie heeft één tag, General. Die is weg. Productie heeft 11 tags, nummer 2 tot en met 12:

- 9 openbare: Algemeen, Wedstrijden, Spelers & staf, Transfers & geruchten, Sfeer & supporters, Forum & fansite, Sport overig, Offtopics en Oud-spelers. Zes daarvan zijn primaire tags.
- Tag 8 is afgeschermd en tag 12 is verborgen. Die staan erin zonder naam, slug en beschrijving.

Alle tags hebben de kleur `#0061ac` en een eigen pictogram.

### Rangen

Geen: `fof/gamification` staat uit en de tabel `ranks` bestaat niet, net als in een schone installatie.
