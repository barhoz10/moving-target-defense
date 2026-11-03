<?php
// Handler for the landing/home view (public route value renamed via route-map).
// Response body is byte-identical to the original 'home' handler.
function render_landing(PDO $pdo): void {
    echo "<h1>SupportDesk (original)</h1><ul>"
       . "<li><a href='?page=lookup&id=1'>user lookup</a></li>"
       . "<li><a href='?page=guestbook'>guestbook</a></li></ul>";
}
