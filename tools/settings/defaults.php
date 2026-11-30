<?php
/*
 * Prints tools/settings/defaults.json: the settings of a fresh install of this
 * repository's composer.lock, with every installed extension switched on.
 *
 * Never run this on the production server. Run it in a throwaway install:
 *
 *   1. composer install --no-dev, in a copy of the repository
 *   2. php flarum install --file=install.yml, with SQLite and no `settings:`
 *      in install.yml, so the installer writes its own defaults
 *   3. php flarum extension:enable <id>, for every installed extension
 *   4. php tools/settings/defaults.php > tools/settings/defaults.json
 *
 * A setting's default is its value in that database, otherwise the default an
 * extension registers in code. `extensions_enabled` is the list a fresh install
 * switches on. Left out: `assets_dirty.*`, which Flarum sets while it runs.
 */

use Flarum\Foundation\Config;
use Flarum\Foundation\InstalledSite;
use Flarum\Foundation\Paths;
use Flarum\Install\Steps\EnableBundledExtensions;
use Illuminate\Database\ConnectionInterface;

$base = dirname(__DIR__, 2);
require $base.'/vendor/autoload.php';

$site = new InstalledSite(
    new Paths(['base' => $base, 'public' => $base.'/public_html', 'storage' => $base.'/storage', 'vendor' => $base.'/vendor']),
    new Config(include $base.'/config.php')
);
$container = $site->bootApp()->getContainer();

$defaults = [];
foreach ($container->make('flarum.settings.default') as $key => $value) {
    $defaults[$key] = is_bool($value) ? ($value ? '1' : '0') : (string) $value;
}
foreach ($container->make(ConnectionInterface::class)->table('settings')->pluck('value', 'key') as $key => $value) {
    $defaults[$key] = (string) $value;
}
$defaults['extensions_enabled'] = json_encode(EnableBundledExtensions::DEFAULT_ENABLED_EXTENSIONS);
foreach (array_keys($defaults) as $key) {
    if (str_starts_with($key, 'assets_dirty.')) {
        unset($defaults[$key]);
    }
}
ksort($defaults, SORT_STRING);

echo json_encode($defaults, JSON_PRETTY_PRINT | JSON_UNESCAPED_SLASHES | JSON_UNESCAPED_UNICODE), "\n";
