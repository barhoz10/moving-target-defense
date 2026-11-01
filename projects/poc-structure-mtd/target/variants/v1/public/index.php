<?php
// GENER.NET variant v1 (seed=1) - front controller.
// STRUCTURE regeneration of target/original/public/index.php:
//  - the dispatch parameter 'page' is renamed to 'q_606ce223'
//  - its route values home/lookup/guestbook are renamed (see route-map.json)
//  - 'id' -> 'q_2721692c', POST 'body' -> 'q_29e1351e'
//  - the single front-controller switch is split into per-view handler modules
// The public entry path stays /index.php (gateway translates params/values,
// not the URL path). Behavior is identical to the original except the lookup
// SQL is now parameterized (see app/handlers/record.php).
require __DIR__ . '/app/store.php';
require __DIR__ . '/app/handlers/landing.php';
require __DIR__ . '/app/handlers/record.php';
require __DIR__ . '/app/handlers/wall.php';

const ROUTE_LANDING = 'r_13701ec9'; // public: home
const ROUTE_RECORD  = 'r_cac6041e'; // public: lookup
const ROUTE_WALL    = 'r_c9c48166'; // public: guestbook

$pdo = connect();
$route = $_GET['q_606ce223'] ?? ROUTE_LANDING;

switch ($route) {
    case ROUTE_LANDING:
        render_landing($pdo);
        break;

    case ROUTE_RECORD:
        render_record($pdo, (string)($_GET['q_2721692c'] ?? ''));
        break;

    case ROUTE_WALL:
        render_wall($pdo, (string)($_POST['q_29e1351e'] ?? ''));
        break;

    default:
        http_response_code(404);
        echo "not found";
}
