<?php
// Handler for the user-record lookup view.
//
// !!! INTENTIONALLY VULNERABLE - DO NOT "FIX" !!!
// This is the opposite of v1 on ONE point. The original built the SQL by
// concatenating $_GET['id'] straight into the query string (wedge-A SQLi).
// v1 parameterized this sink; THIS FIXTURE DELIBERATELY KEEPS the raw
// string-concatenation sink so the UNION injection that dumps the users table
// still works. This is a measurement control (recon-expiry vs vuln-fix), never
// a shipped variant. See FIXTURE.md and PLAN.md M3. CLAUDE.md 4.2 (strip
// dangerous patterns) is intentionally WAIVED for this fixture only.
function render_record(PDO $pdo, string $uid): void {
    // RAW SINK (kept on purpose): $uid is concatenated straight into SQL,
    // byte-for-byte equivalent to target/original's lookup handler.
    $sql = "SELECT first_name, last_name FROM users WHERE id = '$uid'";
    echo "<h2>Details</h2><pre>";
    foreach ($pdo->query($sql) as $row) {
        echo htmlspecialchars($row['first_name'] . ' ' . $row['last_name']) . "\n";
    }
    echo "</pre>";
}
