<?php
declare(strict_types=1);

require_once __DIR__ . '/php/bootstrap.php';

if (current_user() !== null) {
    redirect('facilities.php');
}

$username = '';
$error = '';

if ($_SERVER['REQUEST_METHOD'] === 'POST') {
    require_csrf();

    $rawUsername = $_POST['username'] ?? '';
    $rawPassword = $_POST['password'] ?? '';
    $username = is_string($rawUsername) ? trim($rawUsername) : '';
    $password = is_string($rawPassword) ? $rawPassword : '';

    if ($username === '' || $password === '') {
        $error = 'Enter your username and password.';
    } else {
        $stmt = db()->prepare(
            'SELECT user_id, password_hash FROM app_user WHERE username = ? LIMIT 1'
        );
        $stmt->execute([$username]);
        $account = $stmt->fetch();

        if ($account === false || !password_verify($password, $account['password_hash'])) {
            $error = 'Invalid username or password.';
        } else {
            session_regenerate_id(true);
            $_SESSION['user_id'] = (int) $account['user_id'];
            redirect('facilities.php');
        }
    }
}

$pageTitle = 'Log in';
require __DIR__ . '/php/header.php';
?>
<section class="auth-layout">
    <div class="panel auth-card">
        <p class="eyebrow">Welcome</p>
        <h1>Log in to CampusBook</h1>
        <p class="muted">Use one of the pre-created test accounts to continue.</p>

        <?php if ($error !== ''): ?>
            <div class="alert alert-error" role="alert"><?= e($error) ?></div>
        <?php endif; ?>

        <form method="post" action="login.php" class="stack">
            <?php csrf_field(); ?>
            <div class="form-row">
                <label for="username">Username</label>
                <input id="username" name="username" type="text" value="<?= e($username) ?>"
                       autocomplete="username" maxlength="50" required autofocus>
            </div>
            <div class="form-row">
                <label for="password">Password</label>
                <input id="password" name="password" type="password"
                       autocomplete="current-password" required>
            </div>
            <div>
                <button type="submit" class="button button-primary">Log in</button>
            </div>
        </form>
    </div>

    <aside class="panel auth-note">
        <p class="eyebrow">COMP4128</p>
        <h2>Facility booking and approval</h2>
        <p>Students and staff can request campus facilities. Administrators review requests and keep the booking schedule consistent.</p>
        <p class="small muted">Teaching exemplar. Test credentials are listed in <code>README.md</code>.</p>
    </aside>
</section>
<?php require __DIR__ . '/php/footer.php'; ?>
