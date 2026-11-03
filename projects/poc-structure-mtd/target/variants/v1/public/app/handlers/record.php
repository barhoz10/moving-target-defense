<?php
// Handler for the user-record lookup view.
// DANGEROUS PATTERN REMOVED (CLAUDE.md 4.2, wedge A): the original built the
// SQL by concatenating $_GET['id'] straight into the query string, which let a
// UNION payload dump extra rows. Here the id is bound through a prepared
// statement, so injection no longer returns injected rows. A normal numeric
// lookup returns the same body as the original.
function render_record(PDO $pdo, string $uid): void {
    $sql = "SELECT first_name, last_name FROM users WHERE id = ?";
    $stmt = $pdo->prepare($sql);
    $stmt->execute([$uid]);
    echo "<h2>Details</h2><pre>";
    foreach ($stmt as $row) {
        echo htmlspecialchars($row['first_name'] . ' ' . $row['last_name']) . "\n";
    }
    echo "</pre>";
}
