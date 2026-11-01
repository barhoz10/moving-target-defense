<?php
// Handler for the guestbook/wall view. Stored-XSS behavior is preserved AS-IS
// (out of scope for wedge A): the message body is echoed back without encoding,
// exactly like the original. Insert already uses a prepared statement.
function render_wall(PDO $pdo, string $msg): void {
    if ($msg !== '') {
        $s = $pdo->prepare("INSERT INTO messages (body) VALUES (?)");
        $s->execute([$msg]);
    }
    echo "<h2>Guestbook</h2><form method='post'><input name='body'><button>post</button></form>";
    foreach ($pdo->query("SELECT body FROM messages ORDER BY id DESC LIMIT 20") as $m) {
        echo "<div class='msg'>" . $m['body'] . "</div>";
    }
}
