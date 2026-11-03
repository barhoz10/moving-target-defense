<?php
// GENER.NET TEST FIXTURE v2-buggy (seed=2) - front controller.
// CONTROLLED FIXTURE, NOT A PRODUCT VARIANT. STRUCTURE regeneration of
// target/original/public/index.php (same rename style as v1, derived from seed 2):
//  - dispatch parameter 'page' -> 'q_06b69d2c'
//  - route values home/lookup/guestbook renamed (see route-map.json)
//  - 'id' -> 'q_bd349a83', POST 'body' -> 'q_3783ef85'
//  - the front-controller switch is split into per-view handler modules
// The public entry path stays /index.php (gateway translates params/values).
//
// DELIBERATELY DIFFERENT FROM v1: the lookup SQLi sink is KEPT vulnerable (raw
// string concatenation) on purpose - see app/handlers/record.php and FIXTURE.md.
// This fixture exists only to isolate "recon expired" from "bug was patched".
require __DIR__ . '/app/store.php';
require __DIR__ . '/app/handlers/landing.php';
require __DIR__ . '/app/handlers/record.php';
require __DIR__ . '/app/handlers/wall.php';

const ROUTE_LANDING = 'r_a840fd74'; // public: home
const ROUTE_RECORD  = 'r_36cb0f0d'; // public: lookup
const ROUTE_WALL    = 'r_37736345'; // public: guestbook

$pdo = connect();
$route = $_GET['q_06b69d2c'] ?? ROUTE_LANDING;

switch ($route) {
    case ROUTE_LANDING:
        render_landing($pdo);
        break;

    case ROUTE_RECORD:
        render_record($pdo, (string)($_GET['q_bd349a83'] ?? ''));
        break;

    case ROUTE_WALL:
        render_wall($pdo, (string)($_POST['q_3783ef85'] ?? ''));
        break;

    default:
        http_response_code(404);
        echo "not found";
}
