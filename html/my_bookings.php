<?php
declare(strict_types=1);

require_once __DIR__ . '/php/bootstrap.php';

$user = require_role(['student', 'staff']);
$pdo = db();

if ($_SERVER['REQUEST_METHOD'] === 'POST') {
    require_csrf();

    $action = is_string($_POST['action'] ?? null) ? $_POST['action'] : '';
    $bookingId = filter_var($_POST['booking_id'] ?? null, FILTER_VALIDATE_INT, [
        'options' => ['min_range' => 1],
    ]);

    if ($action !== 'cancel' || $bookingId === false) {
        set_flash('error', 'Invalid cancellation request.');
        redirect('my_bookings.php');
    }

    try {
        $pdo->beginTransaction();
        $stmt = $pdo->prepare(
            'SELECT booking_id, user_id, status FROM booking WHERE booking_id = ? FOR UPDATE'
        );
        $stmt->execute([$bookingId]);
        $booking = $stmt->fetch();

        if ($booking === false || (int) $booking['user_id'] !== (int) $user['user_id']) {
            $pdo->rollBack();
            abort_request(403, 'Access denied', 'You can only cancel your own bookings.');
        }

        if (!in_array($booking['status'], ['PENDING', 'APPROVED'], true)) {
            $pdo->rollBack();
            set_flash('error', 'Only a pending or approved booking can be cancelled. Rejected and cancelled bookings are final.');
            redirect('my_bookings.php');
        }

        // R8: cancellation does not depend on the booking date.
        $update = $pdo->prepare(
            "UPDATE booking
             SET status = 'CANCELLED'
             WHERE booking_id = ? AND user_id = ? AND status IN ('PENDING', 'APPROVED')"
        );
        $update->execute([$bookingId, (int) $user['user_id']]);
        if ($update->rowCount() !== 1) {
            throw new RuntimeException('The booking could not be updated.');
        }

        $pdo->commit();
        set_flash('success', 'Booking cancelled. The record remains in your history as CANCELLED.');
        redirect('my_bookings.php');
    } catch (Throwable $exception) {
        if ($pdo->inTransaction()) {
            $pdo->rollBack();
        }
        error_log('Cancellation failed: ' . $exception->getMessage());
        set_flash('error', 'The booking could not be cancelled. Please try again.');
        redirect('my_bookings.php');
    }
}

$stmt = $pdo->prepare(
    'SELECT b.booking_id, b.booking_date, b.status, b.created_at,
            f.facility_name, f.facility_type, f.location,
            s.start_time, s.end_time
     FROM booking AS b
     JOIN facility AS f ON f.facility_id = b.facility_id
     JOIN slot AS s ON s.slot_code = b.slot_code
     WHERE b.user_id = ?
     ORDER BY b.booking_date, s.start_time, b.booking_id'
);
$stmt->execute([(int) $user['user_id']]);
$bookings = $stmt->fetchAll();

$pageTitle = 'My bookings';
require __DIR__ . '/php/header.php';
?>
<section class="page-header">
    <div>
        <p class="eyebrow">Your requests</p>
        <h1>My bookings</h1>
        <p class="lead">Check each request's status or cancel one of your own pending or approved bookings.</p>
    </div>
    <a class="button button-primary" href="booking.php">Request a booking</a>
</section>

<?php if ($bookings === []): ?>
    <section class="panel empty-state">
        <h2>No bookings yet</h2>
        <p>You have not requested a facility. Choose a facility and a valid future date to make your first request.</p>
        <a class="button button-secondary" href="facilities.php">Browse facilities</a>
    </section>
<?php else: ?>
    <div class="booking-stack">
        <?php foreach ($bookings as $booking): ?>
            <?php $canCancel = in_array($booking['status'], ['PENDING', 'APPROVED'], true); ?>
            <article class="booking-card">
                <div class="booking-card-head">
                    <div>
                        <p class="eyebrow">Booking #<?= (int) $booking['booking_id'] ?></p>
                        <h2><?= e($booking['facility_name']) ?></h2>
                        <p class="muted"><?= e($booking['facility_type']) ?> &middot; <?= e($booking['location']) ?></p>
                    </div>
                    <span class="badge <?= e(status_class($booking['status'])) ?>"><?= e($booking['status']) ?></span>
                </div>
                <dl class="details-grid">
                    <div>
                        <dt>Date</dt>
                        <dd><?= e(format_date($booking['booking_date'])) ?></dd>
                    </div>
                    <div>
                        <dt>Time slot</dt>
                        <dd><?= e(format_slot($booking['start_time'], $booking['end_time'])) ?></dd>
                    </div>
                    <div>
                        <dt>Requested at</dt>
                        <dd><?= e($booking['created_at']) ?></dd>
                    </div>
                </dl>
                <?php if ($canCancel): ?>
                    <div class="card-actions">
                        <form method="post" action="my_bookings.php" class="confirm-cancel"
                              data-message="Cancel this booking? This cannot be undone.">
                            <?php csrf_field(); ?>
                            <input type="hidden" name="action" value="cancel">
                            <input type="hidden" name="booking_id" value="<?= (int) $booking['booking_id'] ?>">
                            <button type="submit" class="button button-danger button-small">Cancel booking</button>
                        </form>
                    </div>
                <?php else: ?>
                    <p class="small muted final-note">This status is final. The booking can no longer be changed.</p>
                <?php endif; ?>
            </article>
        <?php endforeach; ?>
    </div>
<?php endif; ?>
<?php require __DIR__ . '/php/footer.php'; ?>
