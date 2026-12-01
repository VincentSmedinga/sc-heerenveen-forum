# 1. We deployen met GitHub Actions over SSH, in de bestaande mappen

- **Datum:** 1 december 2026
- **Status:** goedgekeurd door de projecteigenaar in [issue #6](https://github.com/VincentSmedinga/sc-heerenveen-forum/issues/6)

Dit is een besluit over de opzet. De deploy-workflow bestaat nog niet; die komt in [issue #15](https://github.com/VincentSmedinga/sc-heerenveen-forum/issues/15).

## Context

Het forum draait op Flarum 2 op shared hosting bij mijn.host, beheerd met DirectAdmin. Elke wijziging moet via een pull request op staging en daarna op productie komen. De manier van deployen moet:

- herhaalbaar zijn en uit één workflowbestand te lezen zijn;
- `composer install`, de migraties en het legen van de cache uitvoeren;
- voor staging en productie werken;
- eenvoudig terug te draaien zijn;
- binnen de grenzen van de hosting passen.

## Besluit

GitHub Actions deployt over SSH en rsync in de mappen die er al zijn. Staging en productie hebben dezelfde mappenindeling en gebruiken dezelfde workflow.

- Composer draait op de runner van GitHub, met PHP 8.4. De complete `vendor/` wordt naast de actieve geüpload en met een hernoeming omgewisseld.
- De deploy schrijft alleen een expliciete lijst van paden uit de repository, plus `vendor/`.
- Een korte storing tijdens een deploy accepteren we. Er is voorlopig geen onderhoudsmodus.
- Terugdraaien is dezelfde workflow uitvoeren voor een eerdere commit van `main`.
- De deploy heeft een eigen SSH-sleutel.

## Waarom

- Eén workflowbestand beschrijft de hele deploy, voor beide omgevingen.
- SSH, rsync en PHP 8.4 zijn op de server aanwezig, en [een runner van GitHub kan de server bereiken](#verbindingstest).
- Mislukt `composer install`, dan stopt de deploy voordat de server is aangeraakt. De PHP-functies die de server uitschakelt, waaronder `exec`, `system`, `passthru`, `shell_exec` en `popen`, spelen op de runner geen rol.
- In de code van Flarum core `2.0.0-rc.8` roept alleen `php flarum info` zo'n functie aan; `migrate`, `assets:publish` en `cache:clear` in core niet. Extensies zijn niet gecontroleerd.
- `composer.lock` bevat 176 pakketten, zonder dev-pakketten en zonder Composer-plugins, die allemaal als archief worden gedownload. `vendor/` kan dus buiten de server worden opgebouwd.
- De server bevat gegevens die nergens anders bestaan. Met een lijst van paden raakt de deploy die niet aan.
- Flarum core heeft geen eigen consolecommando om de onderhoudsmodus aan te zetten. Met de hand kan het wel: met `offline` in `config.php`, dat de deploy met rust laat, of voor de standen `low` en `safe` in het beheerpaneel. Zolang een update van core openstaat, toont Flarum in plaats van die twee standen de updatepagina. Doordat `vendor/` van tevoren klaarstaat, verwachten we een korte storing. Die is niet gemeten.

## Alternatieven

| Alternatief | Waarom niet |
| --- | --- |
| De Git-manager van DirectAdmin, met een webhook | De documentatie van DirectAdmin beschrijft geen script dat na een deploy draait. Composer, de migraties en het legen van de cache hebben dan een tweede trigger nodig, en een deel van de deploy staat in het configuratiescherm. De webhook is niet getest; deze reden is genoeg. |
| Een map per release, met een symlink die omschakelt | Voorlopig niet. Er is geen instelling gevonden die de document root van het forumdomein verandert, een symlink als `public_html/` is niet getest, en omschakelen draait een migratie niet terug. Dit kan later alsnog bovenop de gekozen aanpak. |
| `composer install` op de server, over SSH | Op de server niet getest, en het verandert de actieve `vendor/` terwijl het forum draait. |
| De hele projectmap synchroniseren met verwijderen, met een uitsluitlijst | Eén vergeten uitsluiting wist uploads. |
| Een onderhoudsmodus via een vlagbestand dat `config.php` leest en dat de deploy aanmaakt en verwijdert | Voorlopig niet nodig. |
| Terugdraaien door migraties een voor een ongedaan te maken | Gaat makkelijk mis. |
| De sleutel als repository secret | Een workflow op elke branch van deze repository kan zo'n secret lezen. |

## Zo verloopt een deploy

1. De runner haalt de commit op en voert met PHP 8.4 `composer install` uit, zonder dev-pakketten. Mislukt dat, dan gebeurt er op de server niets.
2. De complete `vendor/` wordt op de server naast de actieve map geüpload.
3. De deploy schrijft de paden uit de lijst en wisselt `vendor/` om door te hernoemen.
4. Over SSH draaien met PHP 8.4 (`/usr/local/php84/bin/php`) achtereenvolgens `php flarum migrate`, `php flarum assets:publish` en `php flarum cache:clear`.

Na een nieuwe versie van Flarum core toont Flarum zijn updatepagina in plaats van het forum, totdat `migrate` is uitgevoerd.

De lijst bevat de bestanden van het forum: `composer.json`, `composer.lock`, `extend.php`, `site.php`, `flarum`, `assets/` en wat in de repository in `public_html/` staat. De precieze lijst, de triggers en een controle na afloop horen bij [issue #15](https://github.com/VincentSmedinga/sc-heerenveen-forum/issues/15).

Verwijderen doet de deploy alleen in mappen die volledig van de repository zijn, zoals `vendor/`, `assets/`, `public_html/smilies/` en `public_html/assets/styling/`. Losse bestanden overschrijft hij; die verwijdert hij nooit vanzelf. Verdwijnt zo'n los bestand uit de repository, dan blijft het op de server staan.

## Wat een deploy nooit verwijdert of overschrijft

- `config.php`.
- `storage/`, ook `storage/private-shared/`. De commando's van Flarum zelf mogen de caches daarin legen.
- Alles in `public_html/assets/` dat niet in de repository staat: de avatars, de uploads in `public_html/assets/files/`, het logo en de rest. De gecompileerde en gepubliceerde bestanden in `public_html/assets/` schrijven de commando's van Flarum zelf. Uitgezonderd is `public_html/assets/styling/`: die map is volledig van de repository, dus daarin verwijdert de deploy wel.
- De mappen van DirectAdmin: `logs/`, `stats/` en `public_ftp/`.
- Elk ander bestand dat niet op de lijst van de deploy staat.

## Terugdraaien

Voer dezelfde workflow uit voor een eerdere commit van `main`.

Heeft de deploy die je terugdraait migraties uitgevoerd, zet dan ook de back-up van de database terug die vlak voor die deploy is gemaakt ([issue #16](https://github.com/VincentSmedinga/sc-heerenveen-forum/issues/16)). Wat na die back-up in de database is gekomen, zoals nieuwe berichten, gaat daarbij verloren.

## De SSH-sleutel

- De deploy gebruikt een eigen SSH-sleutel, niet die van een beheerder.
- De sleutel staat als secret in GitHub-omgevingen die alleen workflows op `main` mogen gebruiken. Voor productie is ook goedkeuring nodig.
- Staging en productie staan op hetzelfde hostingaccount. **Elke deploy-sleutel kan daarom bij productie**, ook die van staging.

Het inrichten hoort bij [issue #8](https://github.com/VincentSmedinga/sc-heerenveen-forum/issues/8).

## Verbindingstest

De enige open vraag die deze aanpak onderuit kon halen, was of een runner van GitHub de server over SSH kan bereiken.

**Resultaat: gelukt.** Op 1 december 2026 heeft een door GitHub gehoste runner in drie aparte runs met `ssh-keyscan` de hostsleutels van `h68.mijn.host` op poort 26 opgehaald. SSH-toegang stond aan in het configuratiescherm van mijn.host. De test logde nergens in en gebruikte geen secrets.

| Run | Regio van de runner | Uitkomst |
| --- | --- | --- |
| [46600668822](https://github.com/VincentSmedinga/sc-heerenveen-forum/actions/runs/46600668822) | `centralus` | RSA-, ECDSA- en ED25519-sleutel ontvangen |
| [46600675089](https://github.com/VincentSmedinga/sc-heerenveen-forum/actions/runs/46600675089) | `us-west-2` | Dezelfde drie sleutels |
| [46600680495](https://github.com/VincentSmedinga/sc-heerenveen-forum/actions/runs/46600680495) | `us-west-2` | Dezelfde drie sleutels |

De drie runs startten binnen tien seconden van elkaar en alle runners stonden in de Verenigde Staten. De test laat zien dat de server vanaf GitHub bereikbaar is, niet dat dat vanaf elke runner en op elk moment zo is. De tijdelijke workflow is na de test verwijderd. GitHub bewaart de logs van de runs niet onbeperkt.

## Nog niet gecontroleerd

Op staging te testen:

- of de migraties van extensies werken met de uitgeschakelde PHP-functies;
- of de webserver gewijzigde PHP-bestanden meteen oppakt;
- hoe lang de storing tijdens een deploy duurt.

Ook niet getest is het inloggen vanaf een runner van GitHub; de verbindingstest logt niet in.

Vergelijk vóór de eerste deploy naar productie de mappen waarin de deploy verwijdert met de repository, zodat er niets verdwijnt dat alleen op de server staat.

## Gevolgen

- Een deploy overschrijft `public_html/.htaccess`. De wachtwoordbeveiliging van staging ([issue #12](https://github.com/VincentSmedinga/sc-heerenveen-forum/issues/12)) kan dus niet afhangen van een wijziging in dat bestand op de server.
- Terugdraaien bouwt `vendor/` opnieuw op. Dat werkt alleen zolang de pakketten uit `composer.lock` nog te downloaden zijn.

## Onderzoek

- De server: [inspectie van 30 september 2026](https://github.com/VincentSmedinga/sc-heerenveen-forum/issues/3#issuecomment-5906585269) en [aanvulling van 30 november 2026](https://github.com/VincentSmedinga/sc-heerenveen-forum/issues/3#issuecomment-7283140470).
- Hoe je Flarum 2 deployt: [samenvatting](https://github.com/VincentSmedinga/sc-heerenveen-forum/issues/4#issuecomment-5906185667).
- Hosting en DirectAdmin: [bevindingen](https://github.com/VincentSmedinga/sc-heerenveen-forum/issues/5#issuecomment-5906585589).
- Gegevens die een deploy moet laten staan: [opmerking bij #15](https://github.com/VincentSmedinga/sc-heerenveen-forum/issues/15#issuecomment-7283141232).
