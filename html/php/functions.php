<?php
declare(strict_types=1);

/** Escape text before writing it into HTML. */
function e(mixed $value): string
{
    return htmlspecialchars((string) $value, ENT_QUOTES | ENT_SUBSTITUTE, 'UTF-8');
}

function redirect(string $location): never
{
    header('Location: ' . $location);
    exit;
}

function csrf_token(): string
{
    if (empty($_SESSION['csrf_token'])) {
        $_SESSION['csrf_token'] = bin2hex(random_bytes(32));
    }

    return $_SESSION['csrf_token'];
}

function csrf_field(): void
{
    echo '<input type="hidden" name="csrf" value="' . e(csrf_token()) . '">';
}

function require_csrf(): void
{
    $sent = $_POST['csrf'] ?? '';
    if (!is_string($sent) || !hash_equals(csrf_token(), $sent)) {
        abort_request(400, 'Invalid request', 'Your form session has expired or the security token is missing. Please go back, reload the page and try again.');
    }
}

function set_flash(string $type, string $message): void
{
    $_SESSION['flash'] = [
        'type' => $type === 'success' ? 'success' : 'error',
        'message' => $message,
    ];
}

/** Read and remove the one-time message for the next page. */
function get_flash(): ?array
{
    $flash = $_SESSION['flash'] ?? null;
    unset($_SESSION['flash']);

    return is_array($flash) ? $flash : null;
}

function format_slot(string $startTime, string $endTime): string
{
    return substr($startTime, 0, 5) . ' - ' . substr($endTime, 0, 5);
}

function format_date(string $isoDate): string
{
    $date = DateTimeImmutable::createFromFormat('!Y-m-d', $isoDate);
    return $date === false ? $isoDate : $date->format('D, j M Y');
}

function is_valid_iso_date(string $value): bool
{
    if (!preg_match('/^\d{4}-\d{2}-\d{2}$/', $value)) {
        return false;
    }

    $date = DateTimeImmutable::createFromFormat('!Y-m-d', $value);
    $errors = DateTimeImmutable::getLastErrors();

    return $date !== false
        && $date->format('Y-m-d') === $value
        && ($errors === false || ($errors['warning_count'] === 0 && $errors['error_count'] === 0));
}

function status_class(string $status): string
{
    return 'status-' . strtolower($status);
}

/** Render a simple, consistent error page and stop the request. */
function abort_request(int $status, string $title, string $message): never
{
    http_response_code($status);
    $pageTitle = $title;
    require __DIR__ . '/header.php';
    echo '<section class="panel narrow">';
    echo '<p class="eyebrow">Request could not be completed</p>';
    echo '<h1>' . e($title) . '</h1>';
    echo '<p>' . e($message) . '</p>';
    echo '<p><a class="button button-secondary" href="facilities.php">Back to facilities</a></p>';
    echo '</section>';
    require __DIR__ . '/footer.php';
    exit;
}
