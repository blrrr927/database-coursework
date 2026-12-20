<?php
declare(strict_types=1);

/** Load the signed-in user from the database, or return null for a guest. */
function current_user(): ?array
{
    static $loaded = false;
    static $user = null;

    if ($loaded) {
        return $user;
    }
    $loaded = true;

    if (empty($_SESSION['user_id'])) {
        return null;
    }

    $stmt = db()->prepare(
        'SELECT u.user_id, u.username, u.full_name, u.email, u.role,
                u.department_id, d.department_name
         FROM app_user AS u
         JOIN department AS d ON d.department_id = u.department_id
         WHERE u.user_id = ?'
    );
    $stmt->execute([(int) $_SESSION['user_id']]);
    $row = $stmt->fetch();

    if ($row === false) {
        unset($_SESSION['user_id']);
        return null;
    }

    $user = $row;
    return $user;
}

function require_login(): array
{
    $user = current_user();
    if ($user === null) {
        redirect('login.php');
    }

    return $user;
}

/**
 * Require one of the listed roles. This is a server-side check: a hidden
 * button or a JavaScript check is never used as the access control.
 */
function require_role(array $allowedRoles): array
{
    $user = require_login();

    if (!in_array($user['role'], $allowedRoles, true)) {
        abort_request(403, 'Access denied', 'Your account is not allowed to open this page or perform this action.');
    }

    return $user;
}
