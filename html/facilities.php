<?php
declare(strict_types=1);

require_once __DIR__ . '/php/bootstrap.php';

$user = require_login();
$facilities = db()->query(
    'SELECT facility_id, facility_name, facility_type, capacity, location
     FROM facility
     ORDER BY facility_id'
)->fetchAll();

$types = array_values(array_unique(array_column($facilities, 'facility_type')));
sort($types);
$canBook = in_array($user['role'], ['student', 'staff'], true);
$totalFacilities = count($facilities);

$pageTitle = 'Facilities';
require __DIR__ . '/php/header.php';
?>
<section class="page-header">
    <div>
        <p class="eyebrow">Campus spaces</p>
        <h1>Facilities</h1>
        <p class="lead">Browse the six bookable classrooms, laboratories and sports halls.</p>
    </div>
    <?php if ($canBook): ?>
        <a class="button button-primary" href="booking.php">Request a booking</a>
    <?php endif; ?>
</section>

<section class="panel filter-panel" aria-label="Facility filters">
    <div class="filter-control">
        <label for="facility-filter">Filter by facility type</label>
        <select id="facility-filter" data-filter-target="facility-list">
            <option value="all">All facilities</option>
            <?php foreach ($types as $type): ?>
                <option value="<?= e($type) ?>"><?= e($type) ?></option>
            <?php endforeach; ?>
        </select>
    </div>
    <p id="facility-count" class="filter-count" aria-live="polite">
        Showing <?= $totalFacilities ?> of <?= $totalFacilities ?> facilities
    </p>
</section>

<section id="facility-list" class="facility-grid" aria-label="Facility list">
    <?php foreach ($facilities as $facility): ?>
        <article class="card facility-card" data-facility-type="<?= e($facility['facility_type']) ?>">
            <div class="card-topline">
                <span class="type-pill"><?= e($facility['facility_type']) ?></span>
                <span class="facility-number">#<?= (int) $facility['facility_id'] ?></span>
            </div>
            <h2><?= e($facility['facility_name']) ?></h2>
            <dl class="facility-facts">
                <div>
                    <dt>Capacity</dt>
                    <dd><?= (int) $facility['capacity'] ?> people</dd>
                </div>
                <div>
                    <dt>Location</dt>
                    <dd><?= e($facility['location']) ?></dd>
                </div>
            </dl>
            <?php if ($canBook): ?>
                <a class="button button-secondary button-small"
                   href="booking.php?facility_id=<?= (int) $facility['facility_id'] ?>">
                    Request this facility
                </a>
            <?php endif; ?>
        </article>
    <?php endforeach; ?>
</section>
<?php require __DIR__ . '/php/footer.php'; ?>
