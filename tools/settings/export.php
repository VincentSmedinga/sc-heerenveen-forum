<?php
/*
 * Exports what the admin panel configures, filtered on the server.
 *
 * Don't run this file directly: tools/export-settings.py sends it to PHP
 * through standard input, with the constant POLICY (the allowlist and the
 * defaults, base64-encoded JSON) defined in front of it, and the forum's
 * folder as the only argument. It writes no file and changes nothing: it
 * loads config.php only to connect, opens a read-only transaction and runs
 * SELECT statements on the tables it exports.
 *
 * A value leaves the server only if its setting is on the allowlist. Errors
 * print a fixed text and the SQLSTATE code, never the driver's message, which
 * can hold the database name, the user name or the host.
 */

ini_set('display_errors', '0');
ini_set('log_errors', '0');
error_reporting(E_ALL);
set_error_handler(function (int $severity, string $message) {
    throw new ErrorException('PHP warning', 0, $severity);
});

function fail(string $message, ?Throwable $e = null): void
{
    $code = $e instanceof PDOException ? ' (SQLSTATE '.preg_replace('/[^0-9A-Z]/', '', (string) $e->getCode()).')' : '';
    fwrite(STDERR, 'export failed: '.$message.$code."\n");
    exit(1);
}

function connect(array $db): PDO
{
    $options = [PDO::ATTR_ERRMODE => PDO::ERRMODE_EXCEPTION, PDO::ATTR_STRINGIFY_FETCHES => true];
    switch ($db['driver'] ?? '') {
        case 'mysql':
        case 'mariadb':
            $dsn = isset($db['unix_socket']) && $db['unix_socket'] !== ''
                ? 'mysql:unix_socket='.$db['unix_socket']
                : 'mysql:host='.($db['host'] ?? 'localhost').';port='.($db['port'] ?? 3306);
            $dsn .= ';dbname='.($db['database'] ?? '').';charset='.($db['charset'] ?? 'utf8mb4');
            $pdo = new PDO($dsn, $db['username'] ?? '', $db['password'] ?? '', $options);
            $pdo->exec('START TRANSACTION READ ONLY');
            return $pdo;
        case 'sqlite':
            $options[PDO::SQLITE_ATTR_OPEN_FLAGS] = PDO::SQLITE_OPEN_READONLY;
            $pdo = new PDO('sqlite:'.($db['database'] ?? ''), null, null, $options);
            $pdo->exec('BEGIN');
            return $pdo;
        default:
            fail('unsupported database driver');
    }
}

/**
 * Runs one SELECT on one exported table; the table is named in errors without its prefix.
 * An optional table, which an extension creates only once it is switched on, gives null when it is missing.
 */
function select(PDO $pdo, string $prefix, string $table, array $columns, string $order, bool $optional = false): ?array
{
    $sql = 'SELECT '.implode(', ', $columns).' FROM '.$prefix.$table.' ORDER BY '.$order;
    try {
        return $pdo->query($sql)->fetchAll(PDO::FETCH_ASSOC);
    } catch (PDOException $e) {
        $missing = $e->getCode() === '42S02' || str_contains($e->getMessage(), 'no such table');
        if ($optional && $missing) {
            return null;
        }
        fail('could not read table '.$table, $e);
    }
}

function flag($value): bool
{
    return (string) $value === '1';
}

function export(PDO $pdo, string $prefix, array $policy): array
{
    $allowed = array_flip($policy['allowlist']);
    $defaults = $policy['defaults'];

    $settings = [];
    foreach (select($pdo, $prefix, 'settings', ['`key`', 'value'], '`key`') as $row) {
        $key = $row['key'];
        $value = $row['value'];
        $entry = [];
        if (array_key_exists($key, $defaults)) {
            $entry['default'] = $defaults[$key];
            $entry['differs'] = (string) $value !== (string) $defaults[$key];
        } else {
            $entry['differs'] = null;
        }
        if (isset($allowed[$key])) {
            $entry['value'] = $value;
        } else {
            $entry['withheld'] = true;
        }
        $settings[$key] = $entry;
    }

    $groups = [];
    foreach (select($pdo, $prefix, 'groups', ['id', 'name_singular', 'name_plural', 'color', 'icon', 'is_hidden', 'position'], 'id') as $row) {
        $hidden = flag($row['is_hidden']);
        $group = ['id' => (int) $row['id']];
        if (! $hidden) {
            $group['name_singular'] = $row['name_singular'];
            $group['name_plural'] = $row['name_plural'];
        }
        $group += ['color' => $row['color'], 'icon' => $row['icon'], 'is_hidden' => $hidden, 'position' => $row['position'] === null ? null : (int) $row['position']];
        $groups[] = $group;
    }

    $permissions = [];
    foreach (select($pdo, $prefix, 'group_permission', ['group_id', 'permission'], 'group_id, permission') as $row) {
        $permissions[$row['group_id']][] = $row['permission'];
    }

    $tags = [];
    $tagColumns = ['id', 'name', 'slug', 'description', 'color', 'icon', 'position', 'parent_id', 'default_sort', 'is_primary', 'is_restricted', 'is_hidden'];
    foreach (select($pdo, $prefix, 'tags', $tagColumns, 'id') as $row) {
        $restricted = flag($row['is_restricted']);
        $hidden = flag($row['is_hidden']);
        $tag = ['id' => (int) $row['id']];
        if (! $restricted && ! $hidden) {
            $tag += ['name' => $row['name'], 'slug' => $row['slug'], 'description' => $row['description']];
        }
        $tag += [
            'color' => $row['color'],
            'icon' => $row['icon'],
            'position' => $row['position'] === null ? null : (int) $row['position'],
            'parent_id' => $row['parent_id'] === null ? null : (int) $row['parent_id'],
            'default_sort' => $row['default_sort'],
            'is_primary' => flag($row['is_primary']),
            'is_restricted' => $restricted,
            'is_hidden' => $hidden,
        ];
        $tags[] = $tag;
    }

    $ranks = select($pdo, $prefix, 'ranks', ['id', 'points', 'name', 'color'], 'id', true);
    if ($ranks !== null) {
        $ranks = array_map(fn ($row) => ['id' => (int) $row['id'], 'points' => (int) $row['points'], 'name' => $row['name'], 'color' => $row['color']], $ranks);
    }

    return ['settings' => $settings, 'groups' => $groups, 'permissions' => $permissions, 'tags' => $tags, 'ranks' => $ranks];
}

try {
    $policy = json_decode(base64_decode(POLICY), true, 512, JSON_THROW_ON_ERROR);
    $forum = $argv[1] ?? '';
    if ($forum === '' || ! is_file($forum.'/config.php')) {
        fail('config.php not found in the given folder');
    }
    $config = (static function (string $file) {
        return include $file;
    })($forum.'/config.php');
    $db = is_array($config) ? ($config['database'] ?? null) : null;
    if (! is_array($db)) {
        fail('config.php has no database settings');
    }
    try {
        $pdo = connect($db);
    } catch (Throwable $e) {
        fail('could not connect to the database', $e);
    }
    unset($config, $db['password']);
    $data = export($pdo, (string) ($db['prefix'] ?? ''), $policy);
    $pdo->rollBack();
    echo json_encode($data, JSON_THROW_ON_ERROR | JSON_UNESCAPED_SLASHES | JSON_UNESCAPED_UNICODE), "\n";
} catch (Throwable $e) {
    fail('unexpected error', $e);
}
