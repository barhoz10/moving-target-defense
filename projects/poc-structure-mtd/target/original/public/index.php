<?php
// Front controller for the PoC "original" app. STRUCTURE here (routes, params,
// handler names) is exactly what the variant-generator will later rename.
require __DIR__ . '/db.php';

$route = $_GET['page'] ?? 'home';

switch ($route) {
    case 'home':
        echo "<h1>SupportDesk (original)</h1><ul>"
           . "<li><a href='?page=lookup&id=1'>user lookup</a></li>"
           . "<li><a href='?page=guestbook'>guestbook</a></li></ul>";
        break;

    case 'lookup':
        // VULNERABLE (wedge A, SQLi): id is concatenated straight into SQL.
        $id = $_GET['id'] ?? '';
        $sql = "SELECT first_name, last_name FROM users WHERE id = '$id'";
        echo "<h2>Details</h2><pre>";
        foreach (db()->query($sql) as $row) {
            echo htmlspecialchars($row['first_name'] . ' ' . $row['last_name']) . "\n";
        }
        echo "</pre>";
        break;

    case 'guestbook':
        // VULNERABLE (stored XSS): body echoed back without encoding.
        $pdo = db();
        if (($_POST['body'] ?? '') !== '') {
            $s = $pdo->prepare("INSERT INTO messages (body) VALUES (?)");
            $s->execute([$_POST['body']]);
        }
        echo "<h2>Guestbook</h2><form method='post'><input name='body'><button>post</button></form>";
        foreach ($pdo->query("SELECT body FROM messages ORDER BY id DESC LIMIT 20") as $m) {
            echo "<div class='msg'>" . $m['body'] . "</div>";
        }
        break;

    default:
        http_response_code(404);
        echo "not found";
}
