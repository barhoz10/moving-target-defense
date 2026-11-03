<?php
// GENER.NET TEST FIXTURE v2-buggy (seed=2) - data layer. STRUCTURE regeneration
// only: renamed from db()/db.php to connect()/store.php. Schema, seed data and
// SQLite semantics are IDENTICAL to target/original (data layer never
// regenerates, CLAUDE.md 4.6).
function connect(): PDO {
    $path = getenv('APP_DB') ?: (sys_get_temp_dir() . '/poc_original.sqlite');
    $fresh = !file_exists($path);
    $pdo = new PDO('sqlite:' . $path);
    $pdo->setAttribute(PDO::ATTR_ERRMODE, PDO::ERRMODE_EXCEPTION);
    if ($fresh) {
        $pdo->exec("CREATE TABLE users (id INTEGER PRIMARY KEY, username TEXT, password TEXT, first_name TEXT, last_name TEXT)");
        $seed = [
            [1, 'admin',  'admin',    'Adam',  'Admin'],
            [2, 'gordonb','abc123',   'Gordon','Brown'],
            [3, 'smithy', 'password', 'Bob',   'Smith'],
        ];
        $stmt = $pdo->prepare("INSERT INTO users VALUES (?,?,?,?,?)");
        foreach ($seed as $r) { $stmt->execute($r); }
        $pdo->exec("CREATE TABLE messages (id INTEGER PRIMARY KEY AUTOINCREMENT, body TEXT)");
    }
    return $pdo;
}
