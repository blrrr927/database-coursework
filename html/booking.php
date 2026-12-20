<?php
declare(strict_types=1);

require_once __DIR__ . '/php/bootstrap.php';

$user = require_role(['student', 'staff']);
$pdo = db();

$facilities = $pdo->query(
    'SELECT facility_id, facility_name, facility_type, location
     FROM facility
     ORDER BY facility_id'
)->fetchAll();
$facilityById = [];
foreach ($facilities as $facility) {
    $facilityById[(int) $facility['facility_id']] = $facility;
}

$slots = $pdo->query(
    'SELECT slot_code, start_time, end_time FROM slot ORDER BY start_time'
)->fetchAll();
$slotCodes = array_column($slots, 'slot_code');

$method = $_SERVER['REQUEST_METHOD'] ?? 'GET';
$rawFacility = $method === 'POST' ? ($_POST['facility_id'] ?? '') : ($_GET['facility_id'] ?? '');
$rawDate = $method === 'POST' ? ($_POST['booking_date'] ?? '') : ($_GET['date'] ?? '');
$rawSlot = $method === 'POST' ? ($_POST['slot_code'] ?? '') : '';

$selectedFacilityId = is_string($rawFacility) ? trim($rawFacility) : '';
$selectedDate = is_string($rawDate) ? trim($rawDate) : '';
$selectedSlot = is_string($rawSlot) ? trim($rawSlot) : '';

$errors = [];
$today = new DateTimeImmutable('today');
$tomorrow = $today->modify('+1 day');

if ($method === 'POST') {
    require_csrf();

    $validFacilityId = null;
    if ($selectedFacilityId === '') {
        $errors[] = 'Please select a facility.';
    } elseif (!ctype_digit($selectedFacilityId) || !isset($facilityById[(int) $selectedFacilityId])) {
        $errors[] = 'Please select a valid facility from the list.';
    } else {
        $validFacilityId = (int) $selectedFacilityId;
    }

    if ($selectedDate === '') {
        $errors[] = 'Please choose a booking date.';
    } elseif (!is_valid_iso_date($selectedDate)) {
        $errors[] = 'Please enter a valid booking date in YYYY-MM-DD format.';
    } else {
        $dateObject = DateTimeImmutable::createFromFormat('!Y-m-d', $selectedDate);
        if ($dateObject === false || $dateObject <= $today) {
            $errors[] = 'The booking date must be later than today, judged in China Standard Time.';
        }
    }

    if ($selectedSlot === '') {
        $errors[] = 'Please choose a time slot.';
    } elseif (!in_array($selectedSlot, $slotCodes, true)) {
        $errors[] = 'Please choose one of the six fixed time slots.';
    }

    // This is a documented design choice: one user may not hold two active
    // requests for the same facility/date/slot. It also handles double submits.
    if ($errors === [] && $validFacilityId !== null) {
        $stmt = $pdo->prepare(
            "SELECT booking_id
             FROM booking
             WHERE user_id = ? AND facility_id = ? AND booking_date = ? AND slot_code = ?
               AND status IN ('PENDING', 'APPROVED')
             LIMIT 1"
        );
        $stmt->execute([(int) $user['user_id'], $validFacilityId, $selectedDate, $selectedSlot]);
        if ($stmt->fetch() !== false) {
            $errors[] = 'You already have a pending or approved request for this facility, date and time.';
        }
    }

    if ($errors === [] && $validFacilityId !== null) {
        try {
            $stmt = $pdo->prepare(
                "INSERT INTO booking (user_id, facility_id, booking_date, slot_code, status)
                 VALUES (?, ?, ?, ?, 'PENDING')"
            );
            $stmt->execute([(int) $user['user_id'], $validFacilityId, $selectedDate, $selectedSlot]);
            set_flash('success', 'Booking request submitted. It is now waiting for administrator approval.');
            redirect('my_bookings.php');
        } catch (Throwable $exception) {
            error_log('Booking insert failed: ' . $exception->getMessage());
            $errors[] = 'We could not save your booking request. Please check the details and try again.';
        }
    }
}

$viewFacilityId = null;
if (ctype_digit($selectedFacilityId) && isset($facilityById[(int) $selectedFacilityId])) {
    $viewFacilityId = (int) $selectedFacilityId;
}

$approvedSlots = [];
$showAvailability = false;
if ($viewFacilityId !== null && is_valid_iso_date($selectedDate)) {
    $stmt = $pdo->prepare(
        "SELECT slot_code
         FROM booking
         WHERE facility_id = ? AND booking_date = ? AND status = 'APPROVED'"
    );
    $stmt->execute([$viewFacilityId, $selectedDate]);
    foreach ($stmt->fetchAll(PDO::FETCH_COLUMN) as $code) {
        $approvedSlots[$code] = true;
    }
    $showAvailability = true;
}

$pageTitle = 'Request a booking';
require __DIR__ . '/php/header.php';
?>
<section class="page-header">
    <div>
        <p class="eyebrow">New request</p>
        <h1>Request a booking</h1>
        <p class="lead">Choose a facility and a date to see which slots already have an approved booking.</p>
    </div>
</section>

<?php if ($errors !== []): ?>
    <div class="alert alert-error" role="alert">
        <strong>Please correct the following:</strong>
        <ul>
            <?php foreach ($errors as $message): ?>
                <li><?= e($message) ?></li>
            <?php endforeach; ?>
        </ul>
    </div>
<?php endif; ?>

<section class="panel">
    <h2 class="section-title">1. Choose facility and date</h2>
    <form method="get" action="booking.php" class="form-grid" id="availability-form">
        <div class="form-row">
            <label for="availability-facility">Facility</label>
            <select id="availability-facility" name="facility_id" required>
                <option value="">Choose a facility</option>
                <?php foreach ($facilities as $facility): ?>
                    <option value="<?= (int) $facility['facility_id'] ?>"
                        <?= $viewFacilityId === (int) $facility['facility_id'] ? 'selected' : '' ?>>
                        <?= e($facility['facility_name']) ?> &ndash; <?= e($facility['facility_type']) ?>
                    </option>
                <?php endforeach; ?>
            </select>
        </div>
        <div class="form-row">
            <label for="availability-date">Booking date</label>
            <input id="availability-date" name="date" type="date"
                   value="<?= e(is_valid_iso_date($selectedDate) ? $selectedDate : '') ?>"
                   min="<?= e($tomorrow->format('Y-m-d')) ?>" required>
            <p class="hint">Dates must be after today (China Standard Time).</p>
        </div>
        <div class="form-row form-action">
            <button type="submit" class="button button-secondary">Show approved slots</button>
        </div>
    </form>
</section>

<?php if ($showAvailability): ?>
    <section class="panel">
        <div class="section-heading-row">
            <div>
                <p class="eyebrow">Step 2</p>
                <h2 class="section-title">
                    <?= e($facilityById[$viewFacilityId]['facility_name']) ?>
                    &middot; <?= e(format_date($selectedDate)) ?>
                </h2>
            </div>
            <span class="type-pill"><?= e($facilityById[$viewFacilityId]['facility_type']) ?></span>
        </div>
        <p class="muted"><?= e($facilityById[$viewFacilityId]['location']) ?></p>
        <p>Slots marked <strong>Already approved</strong> have an approved booking. You may still submit a request for one: it will wait as PENDING and cannot be approved while that booking remains approved.</p>

        <form method="post" action="booking.php" id="booking-form" novalidate>
            <?php csrf_field(); ?>
            <input type="hidden" name="facility_id" value="<?= (int) $viewFacilityId ?>">
            <input type="hidden" name="booking_date" value="<?= e($selectedDate) ?>">

            <fieldset class="plain-fieldset">
                <legend>Choose one of the six fixed one-hour slots</legend>
                <div class="slot-grid">
                    <?php foreach ($slots as $slot): ?>
                        <?php $isApproved = isset($approvedSlots[$slot['slot_code']]); ?>
                        <label class="slot-option<?= $isApproved ? ' is-approved' : '' ?>">
                            <input type="radio" name="slot_code" value="<?= e($slot['slot_code']) ?>"
                                <?= $selectedSlot === $slot['slot_code'] ? 'checked' : '' ?>>
                            <span class="slot-copy">
                                <span class="slot-time"><?= e(format_slot($slot['start_time'], $slot['end_time'])) ?></span>
                                <span class="slot-state <?= $isApproved ? 'state-approved' : 'state-available' ?>">
                                    <?= $isApproved ? 'Already approved' : 'Available' ?>
                                </span>
                            </span>
                        </label>
                    <?php endforeach; ?>
                </div>
            </fieldset>

            <p id="booking-error" class="form-error" role="alert" tabindex="-1" hidden></p>
            <button type="submit" class="button button-primary">Submit request</button>
        </form>
    </section>
<?php else: ?>
    <section class="panel empty-note">
        <p>Select a facility and a valid date above, then choose <strong>Show approved slots</strong>. A refreshed list will show the six fixed slots and which ones already have an approved booking.</p>
    </section>
<?php endif; ?>

<?php require __DIR__ . '/php/footer.php'; ?>
