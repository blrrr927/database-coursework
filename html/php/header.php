<?php
declare(strict_types=1);

$user = current_user();
$pageTitle = $pageTitle ?? 'CampusBook';
$flash = get_flash();
?>
<!doctype html>
<html lang="en">
<head>
    <meta charset="utf-8">
    <meta name="viewport" content="width=device-width, initial-scale=1">
    <title><?= e($pageTitle) ?> | CampusBook</title>
    <link rel="stylesheet" href="css/style.css">
    <script src="js/app.js" defer></script>
</head>
<body>
<a class="skip-link" href="#main-content">Skip to main content</a>
<header class="site-header">
    <div class="container header-inner">
        <a class="brand" href="index.php" aria-label="CampusBook home">
            <span class="brand-mark" aria-hidden="true">CB</span>
            <span>CampusBook</span>
        </a>

        <?php if ($user !== null): ?>
            <nav aria-label="Main navigation">
                <ul class="nav-list">
                    <li><a class="nav-link" href="facilities.php">Facilities</a></li>
                    <?php if (in_array($user['role'], ['student', 'staff'], true)): ?>
                        <li><a class="nav-link" href="booking.php">Request a booking</a></li>
                        <li><a class="nav-link" href="my_bookings.php">My bookings</a></li>
                    <?php endif; ?>
                    <?php if ($user['role'] === 'administrator'): ?>
                        <li><a class="nav-link" href="admin.php">Admin</a></li>
                    <?php endif; ?>
                    <li class="nav-user">
                        <span><?= e($user['full_name']) ?></span>
                        <small><?= e(ucfirst($user['role'])) ?></small>
                    </li>
                    <li>
                        <form method="post" action="logout.php" class="logout-form">
                            <?php csrf_field(); ?>
                            <button type="submit" class="link-button">Log out</button>
                        </form>
                    </li>
                </ul>
            </nav>
        <?php endif; ?>
    </div>
</header>

<?php if ($flash !== null): ?>
    <div class="container flash-wrap">
        <div class="alert alert-<?= e($flash['type']) ?>" role="<?= $flash['type'] === 'error' ? 'alert' : 'status' ?>">
            <?= e($flash['message']) ?>
        </div>
    </div>
<?php endif; ?>

<main id="main-content">
    <div class="container">
