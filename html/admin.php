<?php
declare(strict_types=1);

require_once __DIR__ . '/php/bootstrap.php';

$user = require_role(['administrator']);

if ($_SERVER['REQUEST_METHOD'] === 'POST') {
    require_csrf();

    $action = is_string($_POST['action'] ?? null) ? $_POST['action'] : '';
    $bookingId = filter_var($_POST['booking_id'] ?? null, FILTER_VALIDATE_INT, [
        'options' => ['min_range' => 1],
    ]);

    if (!in_array($action, ['approve', 'reject'], true) || $bookingId === false) {
        set_flash('error', 'Invalid administrator action.');
        redirect('admin.php');
    }

    $pdo = db();
    $conflictMessage = 'Approval blocked: this facility, date and time slot already has an approved booking. The request remains PENDING.';

    try {
        $pdo->beginTransaction();

        $stmt = $pdo->prepare(
            'SELECT booking_id, facility_id, booking_date, slot_code, status
             FROM booking
             WHERE booking_id = ?
             FOR UPDATE'
        );
        $stmt->execute([$bookingId]);
        $booking = $stmt->fetch();

        if ($booking === false) {
            $pdo->rollBack();
            set_flash('error', 'That booking request no longer exists.');
            redirect('admin.php');
        }

        if ($booking['status'] !== 'PENDING') {
            $pdo->rollBack();
            set_flash('error', 'Only PENDING requests can be approved or rejected. This request is already ' . $booking['status'] . '.');
            redirect('admin.php');
        }

        if ($action === 'approve') {
            // R7: the conflict check happens before any status change.
            $check = $pdo->prepare(
                "SELECT booking_id
                 FROM booking
                 WHERE facility_id = ? AND booking_date = ? AND slot_code = ?
                   AND status = 'APPROVED'
                 LIMIT 1
                 FOR UPDATE"
            );
            $check->execute([$booking['facility_id'], $booking['booking_date'], $booking['slot_code']]);
            if ($check->fetch() !== false) {
                $pdo->rollBack();
                set_flash('error', $conflictMessage);
                redirect('admin.php');
            }
        }

        $newStatus = $action === 'approve' ? 'APPROVED' : 'REJECTED';
        $update = $pdo->prepare(
            "UPDATE booking SET status = ? WHERE booking_id = ? AND status = 'PENDING'"
        );
        $update->execute([$newStatus, $bookingId]);
        if ($update->rowCount() !== 1) {
            throw new RuntimeException('The request was changed by another operation.');
        }

        $pdo->commit();
        set_flash('success', $action === 'approve' ? 'Booking request approved.' : 'Booking request rejected.');
        redirect('admin.php');
    } catch (Throwable $exception) {
        if ($pdo->inTransaction()) {
            $pdo->rollBack();
        }
        error_log('Administrator action failed: ' . $exception->getMessage());
        if ($action === 'approve' && (string) $exception->getCode() === '23000') {
            set_flash('error', $conflictMessage);
        } else {
            set_flash('error', 'The request could not be updated. Please try again.');
        }
        redirect('admin.php');
    }
}

$pdo = db();
$pendingStmt = $pdo->query(
    "SELECT b.booking_id, b.booking_date, b.created_at,
            u.full_name, u.username, u.email, u.role,
            f.facility_name, f.location,
            s.start_time, s.end_time
     FROM booking AS b
     JOIN app_user AS u ON u.user_id = b.user_id
     JOIN facility AS f ON f.facility_id = b.facility_id
     JOIN slot AS s ON s.slot_code = b.slot_code
     WHERE b.status = 'PENDING'
     ORDER BY b.booking_date, s.start_time, b.booking_id"
);
$pending = $pendingStmt->fetchAll();

$allStmt = $pdo->query(
    'SELECT b.booking_id, b.booking_date, b.status, b.created_at,
            u.full_name, u.username,
            f.facility_name, f.location,
            s.start_time, s.end_time
     FROM booking AS b
     JOIN app_user AS u ON u.user_id = b.user_id
     JOIN facility AS f ON f.facility_id = b.facility_id
     JOIN slot AS s ON s.slot_code = b.slot_code
     ORDER BY b.booking_date, s.start_time, b.booking_id'
);
$allBookings = $allStmt->fetchAll();

$pageTitle = 'Administrator';
require __DIR__ . '/php/header.php';
?>
<section class="page-header">
    <div>
        <p class="eyebrow">Administrator</p>
        <h1>Booking approvals</h1>
        <p class="lead">Review pending requests first, then check the complete booking record.</p>
    </div>
</section>

<section aria-labelledby="pending-heading">
    <div class="section-heading-row">
        <div>
            <p class="eyebrow">Action required</p>
            <h2 id="pending-heading">Pending requests <span class="count-pill"><?= count($pending) ?></span></h2>
        </div>
    </div>

    <?php if ($pending === []): ?>
        <div class="panel empty-state">
            <p>There are no pending requests to review.</p>
        </div>
    <?php else: ?>
        <div class="booking-stack">
            <?php foreach ($pending as $request): ?>
                <article class="booking-card pending-card">
                    <div class="booking-card-head">
                        <div>
                            <p class="eyebrow">Request #<?= (int) $request['booking_id'] ?></p>
                            <h3><?= e($request['facility_name']) ?></h3>
                            <p class="muted"><?= e($request['location']) ?></p>
                        </div>
                        <span class="badge status-pending">PENDING</span>
                    </div>
                    <dl class="details-grid">
                        <div>
                            <dt>Requested by</dt>
                            <dd><?= e($request['full_name']) ?> <span class="muted">(<?= e($request['username']) ?>, <?= e($request['role']) ?>)</span></dd>
                        </div>
                        <div>
                            <dt>Email</dt>
                            <dd class="break-text"><?= e($request['email']) ?></dd>
                        </div>
                        <div>
                            <dt>Date</dt>
                            <dd><?= e(format_date($request['booking_date'])) ?></dd>
                        </div>
                        <div>
                            <dt>Time slot</dt>
                            <dd><?= e(format_slot($request['start_time'], $request['end_time'])) ?></dd>
                        </div>
                        <div>
                            <dt>Submitted at</dt>
                            <dd><?= e($request['created_at']) ?></dd>
                        </div>
                    </dl>
                    <div class="card-actions button-row">
                        <form method="post" action="admin.php" class="action-form">
                            <?php csrf_field(); ?>
                            <input type="hidden" name="booking_id" value="<?= (int) $request['booking_id'] ?>">
                            <button type="submit" name="action" value="approve" class="button button-approve button-small">Approve</button>
                            <button type="submit" name="action" value="reject" class="button button-danger button-small">Reject</button>
                        </form>
                    </div>
                </article>
            <?php endforeach; ?>
        </div>
    <?php endif; ?>
</section>

<section class="all-bookings" aria-labelledby="all-heading">
    <div class="section-heading-row">
        <div>
            <p class="eyebrow">Full record</p>
            <h2 id="all-heading">All bookings <span class="count-pill"><?= count($allBookings) ?></span></h2>
        </div>
    </div>
    <div class="booking-stack">
        <?php foreach ($allBookings as $booking): ?>
            <article class="booking-card booking-card-compact">
                <div class="booking-card-head">
                    <div>
                        <p class="eyebrow">Booking #<?= (int) $booking['booking_id'] ?></p>
                        <h3><?= e($booking['facility_name']) ?></h3>
                    </div>
                    <span class="badge <?= e(status_class($booking['status'])) ?>"><?= e($booking['status']) ?></span>
                </div>
                <dl class="details-grid compact-grid">
                    <div>
                        <dt>Requested by</dt>
                        <dd><?= e($booking['full_name']) ?> (<?= e($booking['username']) ?>)</dd>
                    </div>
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
            </article>
        <?php endforeach; ?>
    </div>
</section>
<?php require __DIR__ . '/php/footer.php'; ?>
