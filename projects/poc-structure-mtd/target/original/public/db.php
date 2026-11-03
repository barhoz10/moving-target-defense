<?php
// Shared SQLite bootstrap for the PoC "original" app.
// Deliberately minimal; the vulnerabilities live in the route handlers, not here.
function db(): PDO {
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
