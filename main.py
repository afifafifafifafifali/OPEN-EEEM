version = 1
name = str(input("Enter your journal name: "))
short_name = str(input("Enter your journal short name: "))
timezone = str(input("Enter your timezone name(IANA FORMAT: "))
data = """

<?php

/* THIS IS A SCRIPT GENERATED SYSTEM ,VERSION __version__ . DO NOT EDIT. 
COPYRIGHT(C),OPEN-EEMS PROJECT*/

declare(strict_types=1);

session_start();
date_default_timezone_set('__timezone__');

$dataDir = __DIR__ . DIRECTORY_SEPARATOR . 'data';
$dataFile = $dataDir . DIRECTORY_SEPARATOR . 'editorial.json';
$uploadDir = $dataDir . DIRECTORY_SEPARATOR . 'uploads';

if (!is_dir($dataDir)) {
    mkdir($dataDir, 0775, true);
}

if (!is_dir($uploadDir)) {
    mkdir($uploadDir, 0775, true);
}

function h(string|int|null $value): string
{
    return htmlspecialchars((string) $value, ENT_QUOTES, 'UTF-8');
}

function blankStore(): array
{
    return [
        'next_ids' => [
            'users' => 1,
            'submissions' => 1,
            'reviews' => 1,
            'decisions' => 1,
            'activity_log' => 1,
            'contests' => 1,
            'contest_submissions' => 1,
            'contest_reviews' => 1,
            'contest_final_scores' => 1,
        ],
        'users' => [],
        'submissions' => [],
        'reviews' => [],
        'decisions' => [],
        'activity_log' => [],
        'contests' => [],
        'contest_submissions' => [],
        'contest_reviews' => [],
        'contest_final_scores' => [],
    ];
}

function loadStore(string $dataFile): array
{
    if (!is_file($dataFile)) {
        return blankStore();
    }

    $decoded = json_decode((string) file_get_contents($dataFile), true);
    if (!is_array($decoded)) {
        return blankStore();
    }

    return array_replace_recursive(blankStore(), $decoded);
}

function saveStore(string $dataFile, array $store): void
{
    file_put_contents($dataFile, json_encode($store, JSON_PRETTY_PRINT | JSON_UNESCAPED_SLASHES) . PHP_EOL, LOCK_EX);
}

function nextId(array &$store, string $bucket): int
{
    $id = (int) $store['next_ids'][$bucket];
    $store['next_ids'][$bucket] = $id + 1;

    return $id;
}

function addLog(array &$store, ?int $submissionId, string $actor, string $event): void
{
    $store['activity_log'][] = [
        'id' => nextId($store, 'activity_log'),
        'submission_id' => $submissionId,
        'actor' => $actor,
        'event' => $event,
        'created_at' => date('d-m-Y H:i:s'),
    ];
}

function findById(array $rows, int $id): ?array
{
    foreach ($rows as $row) {
        if ((int) $row['id'] === $id) {
            return $row;
        }
    }

    return null;
}

function findUserByEmail(array $users, string $email): ?array
{
    foreach ($users as $user) {
        if (strtolower($user['email']) === strtolower($email)) {
            return $user;
        }
    }

    return null;
}

function replaceById(array &$rows, int $id, array $replacement): void
{
    foreach ($rows as $index => $row) {
        if ((int) $row['id'] === $id) {
            $rows[$index] = $replacement;
            return;
        }
    }
}

function findSubmissionFile(array $store, int $submissionId, string $fileKey): ?array
{
    $allowedKeys = ['pdf', 'latex', 'supplementary'];
    if (!in_array($fileKey, $allowedKeys, true)) {
        return null;
    }

    $submission = findById($store['submissions'], $submissionId);
    if (!$submission || empty($submission['files'][$fileKey])) {
        return null;
    }

    return $submission['files'][$fileKey];
}

function statusBadge(string $status): string
{
    $class = strtolower(str_replace(' ', '-', $status));

    return '<span class="badge badge-' . h($class) . '">' . h($status) . '</span>';
}

function fileLinks(array $submission): string
{
    if (empty($submission['files'])) {
        return '<span class="small">Files: legacy record has no upload package</span>';
    }

    $links = [];
    foreach (['pdf' => 'PDF', 'latex' => 'LaTeX', 'supplementary' => 'TXT'] as $key => $label) {
        if (!empty($submission['files'][$key])) {
            $links[] = '<a href="?download_submission=' . h($submission['id']) . '&file=' . h($key) . '">' . h($label) . '</a>';
        }
    }

    return '<span class="small">Download: ' . implode(' | ', $links) . '</span>';
}

function latestDecisionForSubmission(array $decisions, int $submissionId): ?array
{
    $latest = null;
    foreach ($decisions as $decision) {
        if ((int) $decision['submission_id'] !== $submissionId) {
            continue;
        }
        if (!$latest || strcmp($decision['created_at'], $latest['created_at']) > 0) {
            $latest = $decision;
        }
    }

    return $latest;
}

function completedAuthorReviews(array $reviews, int $submissionId): array
{
    return array_values(array_filter($reviews, function (array $review) use ($submissionId): bool {
        return (int) $review['submission_id'] === $submissionId
            && !empty($review['completed_at'])
            && trim((string) ($review['comments_to_author'] ?? '')) !== '';
    }));
}

function authorFeedback(array $store, array $submission): string
{
    $decision = latestDecisionForSubmission($store['decisions'], (int) $submission['id']);
    if (!$decision) {
        return '<span class="small">Decision feedback will appear here after an editor records a decision.</span>';
    }

    $html = '<div class="feedback"><strong>Decision Feedback</strong>';
    $html .= '<p><span class="small">Editor decision:</span> ' . h($decision['decision']) . '</p>';
    if (trim((string) ($decision['note'] ?? '')) !== '') {
        $html .= '<p><span class="small">Editor comments:</span> ' . nl2br(h($decision['note'])) . '</p>';
    }

    $authorReviews = completedAuthorReviews($store['reviews'], (int) $submission['id']);
    if (count($authorReviews) > 0) {
        foreach ($authorReviews as $index => $review) {
            $html .= '<p><span class="small">Reviewer ' . h($index + 1) . ' comments:</span> ' . nl2br(h($review['comments_to_author'])) . '</p>';
        }
    } else {
        $html .= '<p><span class="small">Reviewer comments:</span> No author-facing reviewer comments filed yet.</p>';
    }

    return $html . '</div>';
}

function requireFields(array $source, array $fields): array
{
    $clean = [];
    foreach ($fields as $field) {
        $value = trim((string) ($source[$field] ?? ''));
        if ($value === '') {
            throw new RuntimeException('Missing required field: ' . $field);
        }
        $clean[$field] = $value;
    }

    return $clean;
}

function uploadRequiredFile(string $field, string $targetDir, string $baseName, string $extension, string $mimePrefix = ''): array
{
    if (!isset($_FILES[$field]) || !is_array($_FILES[$field])) {
        throw new RuntimeException('Missing required upload: ' . $field);
    }

    $file = $_FILES[$field];
    if (($file['error'] ?? UPLOAD_ERR_NO_FILE) !== UPLOAD_ERR_OK) {
        throw new RuntimeException('Upload failed for: ' . $field);
    }

    $originalName = (string) ($file['name'] ?? '');
    $actualExtension = strtolower(pathinfo($originalName, PATHINFO_EXTENSION));
    if ($actualExtension !== $extension) {
        throw new RuntimeException('Invalid file type for ' . $field . '. Required: .' . $extension);
    }

    if ($mimePrefix !== '' && function_exists('mime_content_type')) {
        $detectedMime = mime_content_type((string) $file['tmp_name']) ?: '';
        if (!str_starts_with($detectedMime, $mimePrefix)) {
            throw new RuntimeException('Invalid file content for ' . $field . '.');
        }
    }

    if (!is_dir($targetDir)) {
        mkdir($targetDir, 0775, true);
    }

    $storedName = $baseName . '.' . $extension;
    $targetPath = $targetDir . DIRECTORY_SEPARATOR . $storedName;
    if (!move_uploaded_file((string) $file['tmp_name'], $targetPath)) {
        throw new RuntimeException('Could not store upload: ' . $field);
    }

    return [
        'original_name' => $originalName,
        'stored_name' => $storedName,
        'path' => str_replace(__DIR__ . DIRECTORY_SEPARATOR, '', $targetPath),
        'size' => (int) ($file['size'] ?? 0),
    ];
}

function reviewsForSubmission(array $store, int $submissionId): array
{
    $result = [];
    foreach ($store['reviews'] as $review) {
        if ((int) $review['submission_id'] !== $submissionId) {
            continue;
        }
        $reviewer = findById($store['users'], (int) $review['reviewer_id']);
        $review['_reviewer_name'] = $reviewer ? $reviewer['name'] : 'Unknown Reviewer';
        $review['_reviewer_expertise'] = $reviewer ? ($reviewer['expertise'] ?? '') : '';
        $result[] = $review;
    }
    usort($result, fn($a, $b) => (int)!empty($a['completed_at']) <=> (int)!empty($b['completed_at']));
    return $result;
}

function contestById(array $store, int $id): ?array
{
    return findById($store['contests'], $id);
}

function contestSubmissionsForContest(array $store, int $contestId): array
{
    return array_values(array_filter($store['contest_submissions'], fn($s) => (int)$s['contest_id'] === $contestId));
}

function contestReviewsForSubmission(array $store, int $submissionId): array
{
    return array_values(array_filter($store['contest_reviews'], fn($r) => (int)$r['contest_submission_id'] === $submissionId));
}

function contestFinalScoreForSubmission(array $store, int $submissionId): ?array
{
    foreach ($store['contest_final_scores'] as $fs) {
        if ((int)$fs['contest_submission_id'] === $submissionId) {
            return $fs;
        }
    }
    return null;
}

function isBannedFromContest(array $contest, int $userId): bool
{
    return in_array($userId, $contest['banned_user_ids'] ?? []);
}

$store = loadStore($dataFile);

foreach ($store['submissions'] as &$submission) {
    $hasReviews = count(array_filter($store['reviews'], fn($r) => (int)$r['submission_id'] === (int)$submission['id'])) > 0;
    $hasDecision = count(array_filter($store['decisions'], fn($d) => (int)$d['submission_id'] === (int)$submission['id'])) > 0;
    
    if ($hasReviews && !$hasDecision && $submission['status'] !== 'Needs Editor Triage') {
        $submission['status'] = 'Needs Editor Triage';
        $submission['updated_at'] = date('d-m-Y H:i:s');
    }
}
unset($submission); 

$flash = '';
$error = '';

if (empty($_SESSION['csrf'])) {
    $_SESSION['csrf'] = bin2hex(random_bytes(16));
}

$hasAdmin = count(array_filter($store['users'], fn (array $user): bool => $user['role'] === 'admin')) > 0;
$downloadSubmissionId = (int) ($_GET['download_submission'] ?? 0);
$downloadFileKey = (string) ($_GET['file'] ?? '');

if ($downloadSubmissionId > 0 && $downloadFileKey !== '') {
    $currentUser = findById($store['users'], (int) ($_SESSION['user_id'] ?? 0));
    $submission = findById($store['submissions'], $downloadSubmissionId);
    $file = findSubmissionFile($store, $downloadSubmissionId, $downloadFileKey);
    $canDownload = $currentUser && $submission && (
        in_array($currentUser['role'], ['admin', 'editor', 'reviewer'], true)
        || (int) $submission['author_id'] === (int) $currentUser['id']
    );

    if (!$canDownload || !$file) {
        http_response_code(403);
        echo 'Forbidden';
        exit;
    }

    $fullPath = __DIR__ . DIRECTORY_SEPARATOR . $file['path'];
    if (!is_file($fullPath)) {
        http_response_code(404);
        echo 'File not found';
        exit;
    }

    header('Content-Type: application/octet-stream');
    header('Content-Disposition: attachment; filename="' . basename((string) $file['original_name']) . '"');
    header('Content-Length: ' . filesize($fullPath));
    readfile($fullPath);
    exit;
}

$downloadContestId = (int) ($_GET['download_contest'] ?? 0);
if ($downloadContestId > 0) {
    $contestSubmission = findById($store['contest_submissions'], $downloadContestId);
    if (!$contestSubmission || empty($contestSubmission['file'])) {
        http_response_code(404);
        echo 'File not found';
        exit;
    }
    $contestFile = $contestSubmission['file'];
    $fullPath = __DIR__ . DIRECTORY_SEPARATOR . $contestFile['path'];
    if (!is_file($fullPath)) {
        http_response_code(404);
        echo 'File not found';
        exit;
    }
    $currentUser = findById($store['users'], (int) ($_SESSION['user_id'] ?? 0));
    $canDownload = $currentUser && in_array($currentUser['role'], ['admin', 'editor', 'reviewer'], true)
        || ($currentUser && (int) $contestSubmission['user_id'] === (int) $currentUser['id']);
    if (!$canDownload) {
        http_response_code(403);
        echo 'Forbidden';
        exit;
    }
    header('Content-Type: application/octet-stream');
    header('Content-Disposition: attachment; filename="' . basename((string) $contestFile['original_name']) . '"');
    header('Content-Length: ' . filesize($fullPath));
    readfile($fullPath);
    exit;
}

if (isset($_GET['view']) && $_GET['view'] === 'accepted_manuscripts') {
    $currentUser = findById($store['users'], (int) ($_SESSION['user_id'] ?? 0));
    if (!$currentUser || !in_array($currentUser['role'], ['admin', 'editor'], true)) {
        http_response_code(403);
        echo 'Access denied';
        exit;
    }
    
    $acceptedSubmissions = array_filter($store['submissions'], function($s) {
        return $s['status'] === 'Accept';
    });
    
    usort($acceptedSubmissions, function($a, $b) {
        return strcmp($b['updated_at'], $a['updated_at']);
    });
    
    ?>
    <!DOCTYPE html>
    <html lang="en">
    <head>
        <meta charset="utf-8">
        <title>Accepted Manuscripts - BHSJCS</title>
        <style>
            body {
                font-family: 'Roboto Mono';
                background: #14130f;
                color: #d9d0b5;
                padding: 20px;
                margin: 0;
            }
            h1 {
                color: #b8d66d;
                font-size: 24px;
                border-bottom: 2px solid #6e684d;
                padding-bottom: 10px;
            }
            table {
                width: 100%;
                border-collapse: collapse;
                margin-top: 20px;
                background: #0f0e0a;
            }
            th, td {
                border: 1px solid #6e684d;
                padding: 8px;
                text-align: left;
            }
            th {
                background: #17150f;
                color: #b8d66d;
            }
            .badge {
                display: inline-block;
                padding: 2px 6px;
                background: #b8d66d;
                color: #14130f;
                font-weight: bold;
                border-radius: 3px;
            }
            .small {
                color: #9d947f;
                font-size: 12px;
            }
            .no-results {
                text-align: center;
                padding: 40px;
                color: #9d947f;
            }
        </style>
    </head>
    <body>
        <h1>Accepted Manuscripts</h1>
        <?php if (count($acceptedSubmissions) === 0): ?>
            <div class="no-results">No accepted manuscripts found.</div>
        <?php else: ?>
            <table>
                <thead>
                    <tr>
                        <th>Tracking Code</th>
                        <th>Title</th>
                        <th>Author</th>
                        <th>Section</th>
                        <th>Date Accepted</th>
                        <th>Downloads</th>
                        <th>Decision Note</th>
                    </tr>
                </thead>
                <tbody>
                    <?php foreach ($acceptedSubmissions as $submission): ?>
                        <?php 
                        $decision = latestDecisionForSubmission($store['decisions'], (int)$submission['id']);
                        ?>
                        <tr>
                            <td><?php echo h($submission['tracking_code']); ?></td>
                            <td><?php echo h($submission['title']); ?></td>
                            <td><?php echo h($submission['author_name']); ?><br><span class="small"><?php echo h($submission['author_email']); ?></span></td>
                            <td><?php echo h($submission['section']); ?></td>
                            <td><?php echo $decision ? h($decision['created_at']) : 'N/A'; ?></td>
                            <td class="download-links">
                                <?php if (!empty($submission['files'])): ?>
                                    <?php if (!empty($submission['files']['pdf'])): ?>
                                        <a href="?download_submission=<?php echo h($submission['id']); ?>&file=pdf" target="_blank">PDF</a>
                                    <?php endif; ?>
                                    <?php if (!empty($submission['files']['latex'])): ?>
                                        | <a href="?download_submission=<?php echo h($submission['id']); ?>&file=latex" target="_blank">LaTeX</a>
                                    <?php endif; ?>
                                    <?php if (!empty($submission['files']['supplementary'])): ?>
                                        | <a href="?download_submission=<?php echo h($submission['id']); ?>&file=supplementary" target="_blank">TXT</a>
                                    <?php endif; ?>
                                <?php else: ?>
                                    <span class="small">No files</span>
                                <?php endif; ?>
                            </td>
                            <td><?php echo $decision && trim($decision['note'] ?? '') !== '' ? nl2br(h($decision['note'])) : '<span class="small">No note</span>'; ?></td>
                        </tr>
                    <?php endforeach; ?>
                </tbody>
            </table>
        <?php endif; ?>
    </body>
    </html>
    <?php
    exit;
}

if (isset($_GET['view']) && $_GET['view'] === 'archived_contests') {
    $archivedContests = array_values(array_filter($store['contests'], fn($c) => $c['status'] === 'ended'));
    ?>
    <!DOCTYPE html>
    <html lang="en">
    <head>
        <meta charset="utf-8">
        <title>Archived Contests - BHSJCS</title>
        <style>
            body { font-family: 'Roboto Mono'; background: #14130f; color: #d9d0b5; padding: 20px; margin: 0; }
            h1 { color: #b8d66d; font-size: 24px; border-bottom: 2px solid #6e684d; padding-bottom: 10px; }
            table { width: 100%; border-collapse: collapse; margin-top: 20px; background: #0f0e0a; }
            th, td { border: 1px solid #6e684d; padding: 8px; text-align: left; }
            th { background: #17150f; color: #b8d66d; }
            .badge { display: inline-block; padding: 2px 6px; background: #b8d66d; color: #14130f; font-weight: bold; border-radius: 3px; }
            .small { color: #9d947f; font-size: 12px; }
            .no-results { text-align: center; padding: 40px; color: #9d947f; }
            a { color: #b8d66d; }
        </style>
    </head>
    <body>
        <h1>Archived Contests</h1>
        <?php if (count($archivedContests) === 0): ?>
            <div class="no-results">No archived contests.</div>
        <?php else: ?>
            <table>
                <thead><tr><th>Name</th><th>Deadline</th><th>Participants</th><th>View</th></tr></thead>
                <tbody>
                <?php foreach (array_reverse($archivedContests) as $c):
                    $participantCount = count(contestSubmissionsForContest($store, (int)$c['id']));
                ?>
                    <tr>
                        <td><strong><?php echo h($c['name']); ?></strong></td>
                        <td><span class="small"><?php echo h($c['deadline']); ?></span></td>
                        <td><?php echo h($participantCount); ?></td>
                        <td><a href="?view=contest&contest_id=<?php echo h($c['id']); ?>" target="_blank">View Results</a></td>
                    </tr>
                <?php endforeach; ?>
                </tbody>
            </table>
        <?php endif; ?>
    </body>
    </html>
    <?php
    exit;
}

$requestMethod = (string) ($_SERVER['REQUEST_METHOD'] ?? 'GET');

if ($requestMethod === 'POST') {
    try {
        $action = (string) ($_POST['action'] ?? '');
        $now = date('d-m-Y H:i:s');

        if ($action !== 'setup_admin' && !hash_equals($_SESSION['csrf'], (string) ($_POST['csrf'] ?? ''))) {
            throw new RuntimeException('Security token mismatch.');
        }

        if ($action === 'setup_admin' && !$hasAdmin) {
            $clean = requireFields($_POST, ['name', 'email', 'password']);
            if (strlen($clean['password']) < 8) {
                throw new RuntimeException('Admin password must be at least 8 characters.');
            }

            $admin = [
                'id' => nextId($store, 'users'),
                'name' => $clean['name'],
                'email' => strtolower($clean['email']),
                'role' => 'admin',
                'expertise' => 'Journal administration',
                'password_hash' => password_hash($clean['password'], PASSWORD_DEFAULT),
                'created_at' => $now,
            ];
            $store['users'][] = $admin;
            addLog($store, null, $admin['email'], 'First admin account created.');
            saveStore($dataFile, $store);
            $_SESSION['user_id'] = $admin['id'];
            header('Location: ./');
            exit;
        }

        if ($action === 'login') {
            $clean = requireFields($_POST, ['email', 'password']);
            $user = findUserByEmail($store['users'], $clean['email']);
            if (!$user || !password_verify($clean['password'], $user['password_hash'])) {
                throw new RuntimeException('Invalid email or password.');
            }
            $_SESSION['user_id'] = (int) $user['id'];
            header('Location: ./');
            exit;
        }

        if ($action === 'register_submitter' && $hasAdmin) {
            $clean = requireFields($_POST, ['name', 'email', 'password']);
            if (findUserByEmail($store['users'], $clean['email'])) {
                throw new RuntimeException('That email is already registered.');
            }
            if (strlen($clean['password']) < 8) {
                throw new RuntimeException('Password must be at least 8 characters.');
            }

            $submitter = [
                'id' => nextId($store, 'users'),
                'name' => $clean['name'],
                'email' => strtolower($clean['email']),
                'role' => 'submitter',
                'expertise' => trim((string) ($_POST['affiliation'] ?? '')),
                'password_hash' => password_hash($clean['password'], PASSWORD_DEFAULT),
                'created_at' => $now,
            ];
            $store['users'][] = $submitter;
            addLog($store, null, $submitter['email'], 'Submitter account self-registered.');
            saveStore($dataFile, $store);
            $_SESSION['user_id'] = $submitter['id'];
            header('Location: ./?view=submitter');
            exit;
        }

        if ($action === 'logout') {
            session_destroy();
            header('Location: ./');
            exit;
        }

        if ($action === 'submit_to_contest') {
            $contestId = (int)($_POST['contest_id'] ?? 0);
            $contest = contestById($store, $contestId);
            if (!$contest) throw new RuntimeException('Contest not found.');
            if ($contest['status'] !== 'active') throw new RuntimeException('Contest is not active.');
            if ($now > $contest['deadline'] . ' 23:59:59') throw new RuntimeException('Contest deadline has passed.');

            $currentUser = findById($store['users'], (int) ($_SESSION['user_id'] ?? 0));
            if (!$currentUser) {
                $regClean = requireFields($_POST, ['name', 'email', 'password']);
                if (strlen($regClean['password']) < 8) throw new RuntimeException('Password must be at least 8 characters.');
                if (findUserByEmail($store['users'], $regClean['email'])) throw new RuntimeException('That email is already registered.');
                $currentUser = [
                    'id' => nextId($store, 'users'),
                    'name' => $regClean['name'],
                    'email' => strtolower($regClean['email']),
                    'role' => 'submitter',
                    'expertise' => '',
                    'password_hash' => password_hash($regClean['password'], PASSWORD_DEFAULT),
                    'created_at' => $now,
                ];
                $store['users'][] = $currentUser;
                $_SESSION['user_id'] = (int)$currentUser['id'];
                addLog($store, null, $currentUser['email'], 'Auto-registered via contest submission.');
            }

            if (isBannedFromContest($contest, (int)$currentUser['id'])) throw new RuntimeException('You are banned from this contest.');

            $existingSubmission = current(array_filter($store['contest_submissions'], fn($s) =>
                (int)$s['contest_id'] === $contestId && (int)$s['user_id'] === (int)$currentUser['id']
            ));
            if ($existingSubmission) throw new RuntimeException('You already submitted to this contest.');

            $clean = requireFields($_POST, ['title']);
            $contestUploadDir = $uploadDir . DIRECTORY_SEPARATOR . 'contest_' . $contestId;
            $fileKey = 'contest_pdf_' . nextId($store, 'contest_submissions');
            $fileInfo = uploadRequiredFile('contest_pdf', $contestUploadDir, $fileKey, 'pdf', 'application/pdf');

            $store['contest_submissions'][] = [
                'id' => nextId($store, 'contest_submissions'),
                'contest_id' => $contestId,
                'user_id' => (int)$currentUser['id'],
                'user_name' => $currentUser['name'],
                'title' => $clean['title'],
                'file' => $fileInfo,
                'submitted_at' => $now,
            ];
            addLog($store, null, $currentUser['email'], 'Submitted to contest: ' . $contest['name']);
            saveStore($dataFile, $store);
            header('Location: ?view=contest&contest_id=' . $contestId . '&ctab=myscore');
            exit;
        }

        $currentUser = findById($store['users'], (int) ($_SESSION['user_id'] ?? 0));
        if (!$currentUser) {
            throw new RuntimeException('Login required.');
        }

        if ($action === 'create_user' && $currentUser['role'] === 'admin') {
            $clean = requireFields($_POST, ['name', 'email', 'role', 'password']);
            $allowedRoles = ['editor', 'reviewer', 'submitter'];
            if (!in_array($clean['role'], $allowedRoles, true)) {
                throw new RuntimeException('Invalid role.');
            }
            if (findUserByEmail($store['users'], $clean['email'])) {
                throw new RuntimeException('That email is already registered.');
            }
            if (strlen($clean['password']) < 8) {
                throw new RuntimeException('User password must be at least 8 characters.');
            }

            $store['users'][] = [
                'id' => nextId($store, 'users'),
                'name' => $clean['name'],
                'email' => strtolower($clean['email']),
                'role' => $clean['role'],
                'expertise' => trim((string) ($_POST['expertise'] ?? '')),
                'password_hash' => password_hash($clean['password'], PASSWORD_DEFAULT),
                'created_at' => $now,
            ];
            addLog($store, null, $currentUser['email'], 'Created ' . $clean['role'] . ' account: ' . strtolower($clean['email']));
            saveStore($dataFile, $store);
            $flash = 'User account created.';
        }

        if ($action === 'create_submission' && in_array($currentUser['role'], ['admin', 'submitter'], true)) {
            $clean = requireFields($_POST, ['title', 'section', 'abstract']);
            $trackingCode = 'BHSJCS-' . date('Y') . '-' . str_pad((string) nextId($store, 'submissions'), 4, '0', STR_PAD_LEFT);
            $submissionId = (int) substr($trackingCode, -4);
            $submissionUploadDir = $uploadDir . DIRECTORY_SEPARATOR . $trackingCode;
            $files = [
                'pdf' => uploadRequiredFile('manuscript_pdf', $submissionUploadDir, 'manuscript', 'pdf', 'application/pdf'),
                'latex' => uploadRequiredFile('latex_file', $submissionUploadDir, 'source', 'tex'),
                'supplementary' => uploadRequiredFile('supplementary_txt', $submissionUploadDir, 'supplementary', 'txt'),
            ];
            $store['submissions'][] = [
                'id' => $submissionId,
                'tracking_code' => $trackingCode,
                'title' => $clean['title'],
                'author_id' => (int) $currentUser['id'],
                'author_name' => $currentUser['name'],
                'author_email' => $currentUser['email'],
                'section' => $clean['section'],
                'abstract' => $clean['abstract'],
                'status' => 'Needs Editor Triage',
                'priority' => (int) ($_POST['priority'] ?? 3),
                'editor_id' => null,
                'files' => $files,
                'created_at' => $now,
                'updated_at' => $now,
            ];
            addLog($store, $submissionId, $currentUser['email'], 'New manuscript submitted: ' . $trackingCode);
            saveStore($dataFile, $store);
            $flash = 'Submission received and placed in editor triage.';
        }

            if ($action === 'assign_review' && in_array($currentUser['role'], ['admin', 'editor'], true)) {
    $submissionId = (int) ($_POST['submission_id'] ?? 0);
    $reviewerId = (int) ($_POST['reviewer_id'] ?? 0);
    $submission = findById($store['submissions'], $submissionId);
    $reviewer = findById($store['users'], $reviewerId);
    if (!$submission || !$reviewer || !in_array($reviewer['role'], ['admin', 'reviewer'], true)) {
        throw new RuntimeException('Invalid reviewer assignment.');
    }

    $store['reviews'][] = [
        'id' => nextId($store, 'reviews'),
        'submission_id' => $submissionId,
        'reviewer_id' => $reviewerId,
        'recommendation' => 'Pending',
        'confidence' => 3,
        'task_note' => trim((string) ($_POST['task_note'] ?? 'Evaluate methods, novelty, reproducibility, and suitability for BHSJCS.')),
        'comments_to_editor' => '',
        'comments_to_author' => '',
        'due_at' => trim((string) ($_POST['due_at'] ?? '')) ?: date('d-m-Y', strtotime('+14 days')),
        'completed_at' => null,
    ];
    
    $submission['editor_id'] = (int) $currentUser['id'];
    $submission['updated_at'] = $now;
    
    
    replaceById($store['submissions'], $submissionId, $submission);
    addLog($store, $submissionId, $currentUser['email'], 'Reviewer assigned: ' . $reviewer['email']);
    saveStore($dataFile, $store);
    $flash = 'Reviewer assignment dispatched.';
}
        if ($action === 'file_review' && in_array($currentUser['role'], ['admin', 'reviewer'], true)) {
            $reviewId = (int) ($_POST['review_id'] ?? 0);
            $review = findById($store['reviews'], $reviewId);
            if (!$review || ($currentUser['role'] === 'reviewer' && (int) $review['reviewer_id'] !== (int) $currentUser['id'])) {
                throw new RuntimeException('Invalid review.');
            }

            $review['recommendation'] = (string) ($_POST['recommendation'] ?? 'Major Revision');
            $review['confidence'] = (int) ($_POST['confidence'] ?? 3);
            $review['comments_to_editor'] = trim((string) ($_POST['comments_to_editor'] ?? ''));
            $review['comments_to_author'] = trim((string) ($_POST['comments_to_author'] ?? ''));
            $review['completed_at'] = $now;
            replaceById($store['reviews'], $reviewId, $review);
            addLog($store, (int) $review['submission_id'], $currentUser['email'], 'Review filed.');
            saveStore($dataFile, $store);
            $flash = 'Review filed into the editor dossier.';
        }

        if ($action === 'record_decision' && in_array($currentUser['role'], ['admin', 'editor'], true)) {
            $submissionId = (int) ($_POST['submission_id'] ?? 0);
            $submission = findById($store['submissions'], $submissionId);
            if (!$submission) {
                throw new RuntimeException('Invalid submission.');
            }

            $decision = (string) ($_POST['decision'] ?? 'Revise and Resubmit');
            $store['decisions'][] = [
                'id' => nextId($store, 'decisions'),
                'submission_id' => $submissionId,
                'editor_id' => (int) $currentUser['id'],
                'decision' => $decision,
                'note' => trim((string) ($_POST['note'] ?? '')),
                'created_at' => $now,
            ];
            
            $submission['status'] = $decision;
            $submission['editor_id'] = (int) $currentUser['id'];
            $submission['updated_at'] = $now;
            replaceById($store['submissions'], $submissionId, $submission);
            addLog($store, $submissionId, $currentUser['email'], 'Decision recorded: ' . $decision);
            saveStore($dataFile, $store);
            $flash = 'Decision locked and logged.';
        }


        if ($action === 'create_contest' && $currentUser['role'] === 'admin') {
            $clean = requireFields($_POST, ['name', 'description', 'deadline']);
            $store['contests'][] = [
                'id' => nextId($store, 'contests'),
                'name' => $clean['name'],
                'description' => $clean['description'],
                'deadline' => $clean['deadline'],
                'status' => 'pending',
                'created_by' => (int)$currentUser['id'],
                'banned_user_ids' => [],
                'created_at' => $now,
            ];
            addLog($store, null, $currentUser['email'], 'Contest created: ' . $clean['name']);
            saveStore($dataFile, $store);
            $flash = 'Contest "' . $clean['name'] . '" created.';
        }

        if ($action === 'start_contest' && $currentUser['role'] === 'admin') {
            $contestId = (int)($_POST['contest_id'] ?? 0);
            $contest = contestById($store, $contestId);
            if (!$contest) throw new RuntimeException('Contest not found.');
            $contest['status'] = 'active';
            replaceById($store['contests'], $contestId, $contest);
            addLog($store, null, $currentUser['email'], 'Contest started: ' . $contest['name']);
            saveStore($dataFile, $store);
            $flash = 'Contest "' . $contest['name'] . '" is now active.';
        }

        if ($action === 'end_contest' && $currentUser['role'] === 'admin') {
            $contestId = (int)($_POST['contest_id'] ?? 0);
            $contest = contestById($store, $contestId);
            if (!$contest) throw new RuntimeException('Contest not found.');
            $contest['status'] = 'ended';
            replaceById($store['contests'], $contestId, $contest);
            addLog($store, null, $currentUser['email'], 'Contest ended: ' . $contest['name']);
            saveStore($dataFile, $store);
            $flash = 'Contest "' . $contest['name'] . '" has ended.';
        }

        if ($action === 'submit_contest_review' && in_array($currentUser['role'], ['admin', 'reviewer'], true)) {
            $submissionId = (int)($_POST['contest_submission_id'] ?? 0);
            $submission = findById($store['contest_submissions'], $submissionId);
            if (!$submission) throw new RuntimeException('Contest submission not found.');

            $contest = contestById($store, (int)$submission['contest_id']);
            if (!$contest || $contest['status'] !== 'active') throw new RuntimeException('Contest is not active.');

            $existingReview = current(array_filter($store['contest_reviews'], fn($r) =>
                (int)$r['contest_submission_id'] === $submissionId && (int)$r['reviewer_id'] === (int)$currentUser['id']
            ));
            if ($existingReview) throw new RuntimeException('You already reviewed this submission.');

            $score = (int)($_POST['score'] ?? 0);
            if ($score < 0 || $score > 100) throw new RuntimeException('Score must be between 0 and 100.');
            $comment = trim((string)($_POST['comment'] ?? ''));

            $store['contest_reviews'][] = [
                'id' => nextId($store, 'contest_reviews'),
                'contest_submission_id' => $submissionId,
                'reviewer_id' => (int)$currentUser['id'],
                'reviewer_name' => $currentUser['name'],
                'score' => $score,
                'comment' => $comment,
                'submitted_at' => $now,
            ];
            addLog($store, null, $currentUser['email'], 'Contest review submitted for submission #' . $submissionId);
            saveStore($dataFile, $store);
            header('Location: ?view=contest&contest_id=' . $submission['contest_id'] . '&ctab=review');
            exit;
        }

        if ($action === 'submit_contest_final_score' && in_array($currentUser['role'], ['admin', 'editor'], true)) {
            $submissionId = (int)($_POST['contest_submission_id'] ?? 0);
            $submission = findById($store['contest_submissions'], $submissionId);
            if (!$submission) throw new RuntimeException('Contest submission not found.');

            $fsScore = (int)($_POST['final_score'] ?? 0);
            if ($fsScore < 0 || $fsScore > 100) throw new RuntimeException('Score must be between 0 and 100.');

            $existing = contestFinalScoreForSubmission($store, $submissionId);
            if ($existing) {
                $existing['final_score'] = $fsScore;
                $existing['editor_id'] = (int)$currentUser['id'];
                $existing['submitted_at'] = $now;
                replaceById($store['contest_final_scores'], (int)$existing['id'], $existing);
            } else {
                $store['contest_final_scores'][] = [
                    'id' => nextId($store, 'contest_final_scores'),
                    'contest_submission_id' => $submissionId,
                    'editor_id' => (int)$currentUser['id'],
                    'final_score' => $fsScore,
                    'submitted_at' => $now,
                ];
            }
            addLog($store, null, $currentUser['email'], 'Contest final score set for submission #' . $submissionId);
            saveStore($dataFile, $store);
            header('Location: ?view=contest&contest_id=' . $submission['contest_id'] . '&ctab=score');
            exit;
        }

        if ($action === 'ban_from_contest' && $currentUser['role'] === 'admin') {
            $contestId = (int)($_POST['contest_id'] ?? 0);
            $userId = (int)($_POST['user_id'] ?? 0);
            $contest = contestById($store, $contestId);
            if (!$contest) throw new RuntimeException('Contest not found.');
            if (!isBannedFromContest($contest, $userId)) {
                $contest['banned_user_ids'][] = $userId;
                replaceById($store['contests'], $contestId, $contest);
                $user = findById($store['users'], $userId);
                addLog($store, null, $currentUser['email'], 'Banned ' . ($user['email'] ?? 'user#' . $userId) . ' from contest: ' . $contest['name']);
                saveStore($dataFile, $store);
            }
            $flash = 'User banned from contest.';
        }

        if ($action === 'unban_from_contest' && $currentUser['role'] === 'admin') {
            $contestId = (int)($_POST['contest_id'] ?? 0);
            $userId = (int)($_POST['user_id'] ?? 0);
            $contest = contestById($store, $contestId);
            if (!$contest) throw new RuntimeException('Contest not found.');
            $contest['banned_user_ids'] = array_values(array_filter($contest['banned_user_ids'], fn($id) => (int)$id !== $userId));
            replaceById($store['contests'], $contestId, $contest);
            $user = findById($store['users'], $userId);
            addLog($store, null, $currentUser['email'], 'Unbanned ' . ($user['email'] ?? 'user#' . $userId) . ' from contest: ' . $contest['name']);
            saveStore($dataFile, $store);
            $flash = 'User unbanned from contest.';
        }
    } catch (Throwable $throwable) {
        $error = $throwable->getMessage();
    }
}

$currentUser = findById($store['users'], (int) ($_SESSION['user_id'] ?? 0));
$isSetup = !$hasAdmin && !$currentUser;
$needsLogin = $hasAdmin && !$currentUser;
$view = (string) ($_GET['view'] ?? ($currentUser['role'] ?? 'login'));
$allowedViews = ['admin', 'editor', 'submitter', 'reviewer', 'guidelines', 'contest', 'archived_contests'];
if (!in_array($view, $allowedViews, true)) {
    $view = $currentUser['role'] ?? 'login';
}

$reviewers = array_values(array_filter($store['users'], fn (array $user): bool => in_array($user['role'], ['admin', 'reviewer'], true)));
$submissions = $store['submissions'];
usort($submissions, function (array $left, array $right): int {
    return ((int) $left['priority'] <=> (int) $right['priority']) ?: strcmp($right['updated_at'], $left['updated_at']);
});
$reviews = $store['reviews'];
usort($reviews, fn (array $left, array $right): int => strcmp((string) ($right['completed_at'] ?? $right['due_at']), (string) ($left['completed_at'] ?? $left['due_at'])));
$decisions = array_reverse($store['decisions']);
$log = array_slice(array_reverse($store['activity_log']), 0, 12);

$counts = [
    'triage' => count(array_filter($store['submissions'], fn (array $s): bool => $s['status'] === 'Needs Editor Triage')),
    'underReview' => count(array_filter($store['reviews'], fn (array $r): bool => empty($r['completed_at']))),
    'pendingReviews' => count(array_filter($store['reviews'], fn (array $r): bool => empty($r['completed_at']))),
    'decided' => count($store['decisions']),
];
?>
<!DOCTYPE html>
<html lang="en">
<head>
    <meta charset="utf-8">
    <meta name="viewport" content="width=device-width, initial-scale=1">
    <title>BHSJCS Editorial Manager</title>
    <link href="https://fonts.googleapis.com/css2?family=Roboto+Mono&display=swap" rel="stylesheet">


    <style>
        :root {
            --ink: #d9d0b5;
            --muted: #9d947f;
            --paper: #14130f;
            --panel: #1c1a14;
            --line: #6e684d;
            --accent: #b8d66d;
            --warning: #d4b65a;
            --danger: #d46d5a;
        }

        * { box-sizing: border-box; }

        body {
            margin: 0;
            color: var(--ink);
            background:
                repeating-linear-gradient(0deg, rgba(255, 255, 255, .025), rgba(255, 255, 255, .025) 1px, transparent 1px, transparent 24px),
                radial-gradient(circle at 50% 0%, #292717 0, var(--paper) 42rem);
            font-family: 'Roboto Mono';
            font-size: 15px;
        }

        a { color: var(--accent); }

        header, main, footer {
            width: min(1180px, calc(100% - 24px));
            margin: 0 auto;
        }

        header {
            padding: 18px 0 12px;
            border-bottom: 3px double var(--line);
        }

        h1, h2, h3 {
            font-family: Georgia, "Times New Roman", serif;
            letter-spacing: 0;
            margin: 0 0 10px;
        }

        h1 {
            font-size: 28px;
            line-height: 1;
            font-family: 'Roboto Mono';
            text-shadow: 0 0 14px rgba(184, 214, 109, .22);
        }

        h2 { font-size: 22px; }
        h3 { font-size: 18px; }

        marquee {
            border: 1px solid var(--line);
            color: var(--warning);
            padding: 4px;
            background: #090907;
        }

        nav {
            display: flex;
            flex-wrap: wrap;
            gap: 8px;
            margin-top: 12px;
        }

        nav a, button, input, textarea, select {
            border: 1px solid var(--line);
            background: #0d0c09;
            color: var(--ink);
            font: inherit;
        }

        nav a, button {
            padding: 6px 10px;
            cursor: pointer;
            text-decoration: none;
        }

        nav a[aria-current="page"], button:hover, nav a:hover {
            color: #0d0c09;
            background: var(--accent);
        }

        main { padding: 18px 0 30px; }

        .grid {
            display: grid;
            grid-template-columns: repeat(12, 1fr);
            gap: 14px;
        }

        .span-12 { grid-column: span 12; }
        .span-8 { grid-column: span 8; }
        .span-6 { grid-column: span 6; }
        .span-4 { grid-column: span 4; }

        fieldset, .panel {
            border: 3px double var(--line);
            background: rgba(28, 26, 20, .92);
            padding: 12px;
            min-width: 0;
        }

        legend {
            color: var(--accent);
            padding: 0 8px;
            text-transform: uppercase;
        }

        .stats {
            display: grid;
            grid-template-columns: repeat(4, 1fr);
            gap: 8px;
            margin: 12px 0;
        }

        .stat {
            border: 1px solid var(--line);
            padding: 10px;
            background: #0f0e0a;
        }

        .stat strong {
            display: block;
            color: var(--accent);
            font-size: 26px;
        }

        table {
            width: 100%;
            border-collapse: collapse;
            background: #0f0e0a;
        }

        th, td {
            border: 1px solid var(--line);
            padding: 7px;
            vertical-align: top;
            text-align: left;
        }

        th {
            color: var(--accent);
            background: #17150f;
        }

        label {
            display: block;
            margin: 8px 0;
        }

        input, textarea, select {
            display: block;
            width: 100%;
            margin-top: 3px;
            padding: 6px;
        }

        textarea {
            min-height: 96px;
            resize: vertical;
        }

        .inline-form {
            display: grid;
            grid-template-columns: 1fr auto;
            gap: 8px;
            align-items: end;
        }

        .badge {
            display: inline-block;
            border: 1px solid var(--line);
            padding: 2px 5px;
            color: var(--paper);
            background: var(--warning);
            font-weight: bold;
        }

        .badge-under-review, .badge-minor-revision, .badge-accept { background: var(--accent); }
        .badge-reject { background: var(--danger); }

        .flash, .error {
            border: 1px dashed var(--accent);
            padding: 8px;
            margin-bottom: 12px;
            color: var(--accent);
            background: #090907;
        }

        .error {
            border-color: var(--danger);
            color: var(--danger);
        }

        .small {
            color: var(--muted);
            font-size: 13px;
        }

        .feedback {
            border-top: 1px dashed var(--line);
            margin-top: 8px;
            padding-top: 8px;
            white-space: normal;
        }

        .feedback p {
            margin: 6px 0 0;
        }

        footer {
            border-top: 3px double var(--line);
            padding: 14px 0;
            color: var(--muted);
        }

        /* Filed review row in workbench */
        tr.review-row-filed {
            opacity: 0.78;
        }
        tr.review-row-filed td {
            border-color: var(--accent);
        }
        .filed-notice {
            display: inline-block;
            border: 1px solid var(--accent);
            color: var(--accent);
            padding: 3px 7px;
            font-size: 12px;
            margin-bottom: 6px;
        }

        /*  Review Dossier  */

        .dossier-toolbar {
            display: flex;
            flex-wrap: wrap;
            align-items: center;
            gap: 12px;
            margin-bottom: 14px;
        }

        .dossier-search-wrap {
            display: flex;
            align-items: center;
            gap: 8px;
            flex: 1;
            min-width: 200px;
        }

        #dossierSearch {
            flex: 1;
            display: block;
            width: auto;
            margin-top: 0;
            padding: 6px 10px;
            border: 1px solid var(--accent);
            background: #0d0c09;
            color: var(--ink);
            font: inherit;
        }

        #dossierSearch:focus {
            outline: none;
            box-shadow: 0 0 0 2px rgba(184,214,109,.3);
        }

        .review-card.search-match-card {
            outline: 1px solid var(--accent);
        }

        .dossier-submission {
            margin-bottom: 22px;
            display: none;
        }

        .dossier-submission:last-child {
            margin-bottom: 0;
        }

        .dossier-header {
            display: flex;
            flex-wrap: wrap;
            align-items: baseline;
            gap: 10px;
            border-bottom: 1px solid var(--line);
            padding-bottom: 6px;
            margin-bottom: 10px;
        }

        .dossier-header h3 {
            margin: 0;
            font-size: 15px;
            color: var(--accent);
        }

        .dossier-reviews {
            display: grid;
            grid-template-columns: repeat(auto-fill, minmax(280px, 1fr));
            gap: 10px;
        }

        .review-card {
            border: 1px solid var(--line);
            background: #0d0c09;
            padding: 10px;
        }

        .review-card.review-pending {
            border-style: dashed;
            opacity: .7;
        }

        .review-card-header {
            display: flex;
            justify-content: space-between;
            align-items: flex-start;
            gap: 6px;
            margin-bottom: 8px;
        }

        .review-card-reviewer {
            font-weight: bold;
            font-size: 13px;
            color: var(--ink);
        }

        .review-card-reviewer span {
            display: block;
            font-weight: normal;
            color: var(--muted);
            font-size: 12px;
        }

        .review-card-meta {
            font-size: 12px;
            color: var(--muted);
            text-align: right;
            white-space: nowrap;
        }

        .review-card-section {
            margin-top: 7px;
            padding-top: 7px;
            border-top: 1px dashed var(--line);
            font-size: 13px;
        }

        .review-card-section-label {
            color: var(--muted);
            text-transform: uppercase;
            font-size: 11px;
            margin-bottom: 3px;
        }

        .review-card-section p {
            margin: 0;
            white-space: pre-wrap;
            line-height: 1.5;
        }

        .dossier-empty {
            color: var(--muted);
            font-size: 13px;
            padding: 4px 0;
        }

        .confidence-dots {
            display: inline-flex;
            gap: 3px;
            vertical-align: middle;
        }

        .confidence-dots span {
            display: inline-block;
            width: 8px;
            height: 8px;
            border: 1px solid var(--line);
            background: transparent;
        }

        .confidence-dots span.filled {
            background: var(--accent);
        }

        @media (max-width: 860px) {
            .span-8, .span-6, .span-4 { grid-column: span 12; }
            .stats, .inline-form { grid-template-columns: 1fr; }
            table {
                display: block;
                overflow-x: auto;
                white-space: nowrap;
            }
            .dossier-reviews { grid-template-columns: 1fr; }
        }
    </style>
</head>
<body>
<header>
    <marquee scrollamount="3">__short_name__ EDITORIAL MANAGER // SECURED LEDGER // SERVER TIME: <?php echo h(date('d-m-Y H:i')); ?> __timezone__</marquee>
    <h1>__name__ -  EEMS JOURNAL AND CONTEST MANAGEMENT SYSTEM</h1>
    <p class="small">ULTRA-SECURE SYSTEM</p>
    <?php if ($currentUser): ?>
        <nav aria-label="Main navigation">
            <a href="?view=guidelines" aria-current="<?php echo $view === 'guidelines' ? 'page' : 'false'; ?>">GUIDELINES</a>
            <?php foreach (['admin', 'editor', 'submitter', 'reviewer'] as $availableView): ?>
                <?php if ($currentUser['role'] === 'admin' || $currentUser['role'] === $availableView): ?>
                    <a href="?view=<?php echo h($availableView); ?>" aria-current="<?php echo $view === $availableView ? 'page' : 'false'; ?>"><?php echo h(strtoupper($availableView)); ?></a>
                <?php endif; ?>
            <?php endforeach; ?>
            <?php if (in_array($currentUser['role'], ['admin', 'editor'], true)): ?>
                <button type="button" onclick="window.open('?view=accepted_manuscripts', 'AcceptedManuscripts', 'width=1000,height=600,scrollbars=yes,resizable=yes')">VIEW ACCEPTED</button>
            <?php endif; ?>
            <?php foreach ($store['contests'] as $c): if ($c['status'] !== 'ended'): ?>
                <a href="?view=contest&contest_id=<?php echo h($c['id']); ?>" target="_blank">GO TO CONTEST - <?php echo h(strtoupper($c['name'])); ?></a>
            <?php endif; endforeach; ?>
            <?php if (count(array_filter($store['contests'], fn($c) => $c['status'] === 'ended')) > 0): ?>
                <button type="button" onclick="window.open('?view=archived_contests', 'ArchivedContests', 'width=900,height=500,scrollbars=yes,resizable=yes')">ARCHIVED CONTESTS</button>
            <?php endif; ?>
            <form method="post">
                <input type="hidden" name="csrf" value="<?php echo h($_SESSION['csrf']); ?>">
                <input type="hidden" name="action" value="logout">
                <button type="submit">LOGOUT <?php echo h($currentUser['email']); ?></button>
            </form>
        </nav>
    <?php else: ?>
        <nav aria-label="Public navigation">
            <a href="?view=guidelines" aria-current="<?php echo $view === 'guidelines' ? 'page' : 'false'; ?>">GUIDELINES</a>
            <a href="./" aria-current="<?php echo $view !== 'guidelines' ? 'page' : 'false'; ?>">LOGIN</a>
            <?php foreach ($store['contests'] as $c): if ($c['status'] !== 'ended'): ?>
                <a href="?view=contest&contest_id=<?php echo h($c['id']); ?>" target="_blank">GO TO CONTEST - <?php echo h(strtoupper($c['name'])); ?></a>
            <?php endif; endforeach; ?>
            <?php if (count(array_filter($store['contests'], fn($c) => $c['status'] === 'ended')) > 0): ?>
                <a href="?view=archived_contests" target="_blank">ARCHIVED CONTESTS</a>
            <?php endif; ?>
        </nav>
    <?php endif; ?>
</header>

<main>
    <?php if ($flash !== ''): ?><div class="flash"><?php echo h($flash); ?></div><?php endif; ?>
    <?php if ($error !== ''): ?><div class="error"><?php echo h($error); ?></div><?php endif; ?>

    <?php if ($view === 'guidelines'): ?>
        <section class="panel">
            <h2>Author Guidelines</h2>
            <table>
                <thead><tr><th>Requirement</th><th>Rule</th></tr></thead>
                <tbody>
                <tr><td>Account</td><td>Authors create a submitter account with their real name, email, and affiliation(educational institution/school) before submitting.</td></tr>
                <tr><td>Manuscript PDF</td><td>Upload the final readable manuscript as a PDF file. The system requires a <code>.pdf</code> file. And,the pdf must USE THE IEEE CONFERENCE FORMAT.</td></tr>
                <tr><td>LaTeX Source</td><td>Upload the main LaTeX source as a <code>.tex</code> file so editors can inspect reproducible formatting.</td></tr>
                <tr><td>Supplementary Material</td><td>Upload supplementary notes, links, dataset notes, or code availability text as a <code>.txt</code> file. The supplementary material MUST contain links to the figures. Any material should the reader know about should also be given here!</td></tr>
                <tr><td>Abstract</td><td>Keep the abstract concise and specific about method, data, evaluation, and findings.</td></tr>
                <tr><td>Review Readiness</td><td>Submissions with missing files, unreadable PDFs, or mismatched titles will be rejected.</td></tr>
                <tr><td>AI Usage</td><td>Authors MUST NOT USE AI TO WRITE THEIR MANUSCRIPTS! </td></tr>
                <tr><td>Plagiarism</td><td>Any resource used in the manuscript MUST BE CITED (APA format)! Also, we DO NOT TOLERATE ANY VIRTUAL FORMS OF PLAGIARISM</td></tr>
                <tr><td>Contact</td><td>Questions should be routed to :  <code>afifsaadman2013@gmail.com</code> </td></tr>
                </tbody>
            </table>
        </section>
    <?php elseif ($view === 'contest'): ?>
        <?php
        $contestId = (int)($_GET['contest_id'] ?? 0);
        $contest = contestById($store, $contestId);
        if (!$contest): ?>
            <div class="error">Contest not found.</div>
        <?php else:
            $contestSubmissions = contestSubmissionsForContest($store, $contestId);
            $nowDate = date('d-m-Y H:i:s');
            $canSubmit = $contest['status'] === 'active' && $nowDate <= ($contest['deadline'] . ' 23:59:59');
            if ($currentUser && isBannedFromContest($contest, (int)$currentUser['id'])) $canSubmit = false;
            $myContestSubmission = $currentUser ? current(array_filter($contestSubmissions, fn($s) => (int)$s['user_id'] === (int)$currentUser['id'])) : null;
            $submitBlocked = $currentUser && $myContestSubmission;
            $contestTab = (string)($_GET['ctab'] ?? 'description');
            $allowedTabs = ['description', 'leaderboard', 'submit', 'myscore', 'review', 'score', 'manage'];
            if (!in_array($contestTab, $allowedTabs, true)) $contestTab = 'description';
        ?>
        <style>
            .contest-header { border-bottom: 3px double var(--line); padding-bottom: 12px; margin-bottom: 14px; }
            .contest-header h2 { font-size: 28px; color: var(--accent); margin: 0 0 4px; }
            .contest-header .meta { color: var(--muted); font-size: 13px; }
            .contest-tabs { display: flex; flex-wrap: wrap; gap: 4px; margin-bottom: 14px; border-bottom: 1px solid var(--line); padding-bottom: 4px; }
            .contest-tabs a { padding: 6px 14px; border: 1px solid var(--line); text-decoration: none; color: var(--ink); font-size: 13px; background: #0d0c09; }
            .contest-tabs a.active { background: var(--accent); color: #0d0c09; border-color: var(--accent); }
            .leaderboard-table td:first-child { text-align: center; font-weight: bold; width: 40px; }
            .leaderboard-table .rank-1 { color: gold; }
            .leaderboard-table .rank-2 { color: silver; }
            .leaderboard-table .rank-3 { color: #cd7f32; }
            .score-badge { display: inline-block; background: var(--accent); color: #0d0c09; padding: 2px 10px; font-weight: bold; border-radius: 3px; }
            .contest-submission-box { border: 1px solid var(--line); background: #0d0c09; padding: 10px; margin-bottom: 8px; }
            .contest-submission-box .sub-header { display: flex; justify-content: space-between; margin-bottom: 6px; }
            .contest-submission-box .sub-author { font-weight: bold; }
        </style>
        <div class="contest-header">
            <h2><?php echo h($contest['name']); ?></h2>
            <div class="meta">
                Status: <?php echo statusBadge(ucfirst($contest['status'])); ?>
                &middot; Deadline: <?php echo h($contest['deadline']); ?>
                &middot; Participants: <?php echo h(count($contestSubmissions)); ?>
            </div>
        </div>
        <div class="contest-tabs">
            <a href="?view=contest&contest_id=<?php echo h($contestId); ?>&ctab=description" class="<?php echo $contestTab === 'description' ? 'active' : ''; ?>">Description</a>
            <a href="?view=contest&contest_id=<?php echo h($contestId); ?>&ctab=leaderboard" class="<?php echo $contestTab === 'leaderboard' ? 'active' : ''; ?>">Leaderboard</a>
            <?php if ($canSubmit && !$submitBlocked): ?>
                <a href="?view=contest&contest_id=<?php echo h($contestId); ?>&ctab=submit" class="<?php echo $contestTab === 'submit' ? 'active' : ''; ?>">Submit</a>
            <?php endif; ?>
            <?php if ($myContestSubmission): ?>
                <a href="?view=contest&contest_id=<?php echo h($contestId); ?>&ctab=myscore" class="<?php echo $contestTab === 'myscore' ? 'active' : ''; ?>">My Score</a>
            <?php endif; ?>
            <?php if ($currentUser && in_array($currentUser['role'], ['admin', 'reviewer'], true) && $contest['status'] !== 'pending'): ?>
                <a href="?view=contest&contest_id=<?php echo h($contestId); ?>&ctab=review" class="<?php echo $contestTab === 'review' ? 'active' : ''; ?>">Review</a>
            <?php endif; ?>
            <?php if ($currentUser && in_array($currentUser['role'], ['admin', 'editor'], true) && $contest['status'] !== 'pending'): ?>
                <a href="?view=contest&contest_id=<?php echo h($contestId); ?>&ctab=score" class="<?php echo $contestTab === 'score' ? 'active' : ''; ?>">Score</a>
            <?php endif; ?>
            <?php if ($currentUser && $currentUser['role'] === 'admin'): ?>
                <a href="?view=contest&contest_id=<?php echo h($contestId); ?>&ctab=manage" class="<?php echo $contestTab === 'manage' ? 'active' : ''; ?>">Manage</a>
            <?php endif; ?>
        </div>

        <?php if ($contestTab === 'description'): ?>
            <section class="panel">
                <h3>About this Contest</h3>
                <p><?php echo nl2br(h($contest['description'])); ?></p>
                <p class="small">Deadline: <?php echo h($contest['deadline']); ?> | Status: <?php echo h(ucfirst($contest['status'])); ?></p>
            </section>

        <?php elseif ($contestTab === 'leaderboard'): ?>
            <section class="panel">
                <h3>Leaderboard</h3>
                <?php
                $leaderboard = [];
                foreach ($contestSubmissions as $cs) {
                    if (isBannedFromContest($contest, (int)$cs['user_id'])) continue;
                    $fs = contestFinalScoreForSubmission($store, (int)$cs['id']);
                    $score = $fs ? (int)$fs['final_score'] : null;
                    $leaderboard[] = ['submission' => $cs, 'score' => $score];
                }
                usort($leaderboard, function($a, $b) {
                    if ($a['score'] === null && $b['score'] === null) return 0;
                    if ($a['score'] === null) return 1;
                    if ($b['score'] === null) return -1;
                    return $b['score'] - $a['score'];
                });
                ?>
                <?php if (count($leaderboard) === 0): ?>
                    <p class="small">No submissions yet.</p>
                <?php else: ?>
                    <table class="leaderboard-table">
                        <thead><tr><th>Rank</th><th>Username</th><th>Score</th></tr></thead>
                        <tbody>
                        <?php $rank = 1; foreach ($leaderboard as $entry): ?>
                            <?php $scoreDisplay = $entry['score'] !== null ? '<span class="score-badge">' . h($entry['score']) . '</span>' : '<span class="small">Pending</span>'; ?>
                            <tr>
                                <td class="rank-<?php echo $rank <= 3 ? $rank : ''; ?>"><?php echo h($rank); ?></td>
                                <td><?php echo h($entry['submission']['user_name']); ?></td>
                                <td><?php echo $scoreDisplay; ?></td>
                            </tr>
                        <?php $rank++; endforeach; ?>
                        </tbody>
                    </table>
                <?php endif; ?>
            </section>

        <?php elseif ($contestTab === 'submit' && $canSubmit && !$submitBlocked): ?>
            <fieldset>
                <legend>Submit to Contest</legend>
                <form method="post" enctype="multipart/form-data">
                    <input type="hidden" name="csrf" value="<?php echo h($_SESSION['csrf']); ?>">
                    <input type="hidden" name="action" value="submit_to_contest">
                    <input type="hidden" name="contest_id" value="<?php echo h($contestId); ?>">
                    <?php if (!$currentUser): ?>
                        <label>Name <input name="name" required maxlength="120"></label>
                        <label>Email <input name="email" type="email" required maxlength="160"></label>
                        <label>Password <input name="password" type="password" required minlength="8"></label>
                    <?php endif; ?>
                    <label>Title <input name="title" required maxlength="180"></label>
                    <label>PDF File <input name="contest_pdf" type="file" accept="application/pdf,.pdf" required></label>
                    <p class="small">Deadline: <?php echo h($contest['deadline']); ?>. You can only submit once.</p>
                    <button type="submit">Submit Entry</button>
                </form>
            </fieldset>

        <?php elseif ($contestTab === 'myscore' && $myContestSubmission): ?>
            <section class="panel">
                <h3>My Submission</h3>
                <div class="contest-submission-box">
                    <div class="sub-header">
                        <span class="sub-author"><?php echo h($myContestSubmission['user_name']); ?></span>
                        <span class="small"><?php echo h($myContestSubmission['submitted_at']); ?></span>
                    </div>
                    <p><strong><?php echo h($myContestSubmission['title']); ?></strong></p>
                    <?php if (!empty($myContestSubmission['file'])): ?>
                        <p><a href="?download_contest=<?php echo h($myContestSubmission['id']); ?>" target="_blank">Download PDF</a></p>
                    <?php endif; ?>
                </div>
                <h3>My Score</h3>
                <?php $myFs = contestFinalScoreForSubmission($store, (int)$myContestSubmission['id']); ?>
                <?php if ($myFs): ?>
                    <p>Final Score: <span class="score-badge"><?php echo h($myFs['final_score']); ?></span></p>
                <?php else: ?>
                    <p class="small">Your score is not yet available. Check back after the editor has scored all submissions.</p>
                <?php endif; ?>
            </section>

        <?php elseif ($contestTab === 'review' && $currentUser && in_array($currentUser['role'], ['admin', 'reviewer'], true) && $contest['status'] !== 'pending'): ?>
            <section class="panel">
                <h3>Review Submissions</h3>
                <?php if (count($contestSubmissions) === 0): ?>
                    <p class="small">No submissions yet.</p>
                <?php else: ?>
                    <?php foreach ($contestSubmissions as $cs): ?>
                        <?php
                        $alreadyReviewed = current(array_filter($store['contest_reviews'], fn($r) =>
                            (int)$r['contest_submission_id'] === (int)$cs['id'] && (int)$r['reviewer_id'] === (int)$currentUser['id']
                        ));
                        $allReviews = contestReviewsForSubmission($store, (int)$cs['id']);
                        ?>
                        <div class="contest-submission-box">
                            <div class="sub-header">
                                <span class="sub-author"><?php echo h($cs['user_name']); ?></span>
                                <span class="small"><?php echo h($cs['submitted_at']); ?></span>
                            </div>
                            <p><strong><?php echo h($cs['title'] ?? ''); ?></strong></p>
                            <?php if (!empty($cs['file'])): ?>
                                <p><a href="?download_contest=<?php echo h($cs['id']); ?>" target="_blank">View PDF</a></p>
                            <?php endif; ?>
                            <?php if ($alreadyReviewed): ?>
                                <p><span class="filed-notice">&#10003; You reviewed this. Your score: <?php echo h($alreadyReviewed['score']); ?>/100</span></p>
                                <?php if ($alreadyReviewed['comment']): ?>
                                    <p class="small">Your comment: <?php echo nl2br(h($alreadyReviewed['comment'])); ?></p>
                                <?php endif; ?>
                            <?php elseif ($contest['status'] === 'active'): ?>
                                <form method="post" style="margin-top:8px;border-top:1px dashed var(--line);padding-top:8px">
                                    <input type="hidden" name="csrf" value="<?php echo h($_SESSION['csrf']); ?>">
                                    <input type="hidden" name="action" value="submit_contest_review">
                                    <input type="hidden" name="contest_submission_id" value="<?php echo h($cs['id']); ?>">
                                    <label>Score (0-100)
                                        <input name="score" type="number" min="0" max="100" required>
                                    </label>
                                    <label>Comment <textarea name="comment"></textarea></label>
                                    <button type="submit">Submit Review</button>
                                </form>
                            <?php else: ?>
                                <p class="small">Contest is not active. Cannot review.</p>
                            <?php endif; ?>
                            <?php if (count($allReviews) > 0): ?>
                                <p class="small" style="margin-top:6px"><?php echo count($allReviews); ?> review(s) filed for this submission.</p>
                            <?php endif; ?>
                        </div>
                    <?php endforeach; ?>
                <?php endif; ?>
            </section>

        <?php elseif ($contestTab === 'score' && $currentUser && in_array($currentUser['role'], ['admin', 'editor'], true) && $contest['status'] !== 'pending'): ?>
            <section class="panel">
                <h3>Editor Scoring</h3>
                <p class="small">Contest: <strong><?php echo h($contest['name']); ?></strong> &middot; Submissions: <strong><?php echo h(count($contestSubmissions)); ?></strong></p>
                <?php if (count($contestSubmissions) === 0): ?>
                    <p class="small">No submissions yet.</p>
                <?php else: ?>
                    <style>
                        .review-tip { position: relative; cursor: pointer; border-bottom: 1px dashed var(--accent); }
                        .review-tip:hover .review-popup { display: block; }
                        .review-popup {
                            display: none; position: absolute; z-index: 100;
                            background: #1c1a14; border: 2px solid var(--accent);
                            padding: 10px; min-width: 250px;
                            top: 100%; left: 0; margin-top: 4px;
                            box-shadow: 0 4px 12px rgba(0,0,0,.5);
                        }
                        .review-popup .rv { border-bottom: 1px solid var(--line); padding: 6px 0; }
                        .review-popup .rv:last-child { border-bottom: none; }
                        .review-popup .rv-name { color: var(--accent); font-weight: bold; }
                        .review-popup .rv-comment { color: var(--muted); font-size: 12px; margin-top: 2px; white-space: pre-wrap; }
                        .score-modal {
                            display: none; position: fixed; z-index: 999;
                            left: 0; top: 0; width: 100%; height: 100%;
                            background: rgba(0,0,0,.7);
                        }
                        .score-modal-content {
                            background: #1c1a14; border: 3px double var(--accent);
                            margin: 15% auto; padding: 20px; width: 360px;
                            position: relative;
                        }
                        .score-modal-content h3 { margin: 0 0 12px; }
                        .score-modal-content label { display: block; margin: 10px 0; }
                        .score-modal-content input { width: 100%; }
                        .score-modal-close {
                            position: absolute; top: 8px; right: 12px; cursor: pointer;
                            color: var(--muted); font-size: 22px; border: none; background: none;
                        }
                        .score-modal-close:hover { color: var(--accent); }
                    </style>
                    <table>
                        <thead><tr><th>Participant</th><th>Submission</th><th>Final Score</th><th></th></tr></thead>
                        <tbody>
                        <?php foreach ($contestSubmissions as $cs): ?>
                            <?php
                            $allReviews = contestReviewsForSubmission($store, (int)$cs['id']);
                            $existingFs = contestFinalScoreForSubmission($store, (int)$cs['id']);
                            $modalId = 'scoreModal_' . $cs['id'];
                            ?>
                            <tr>
                                <td>
                                    <span class="review-tip">
                                        <?php echo h($cs['user_name']); ?>
                                        <?php if (count($allReviews) > 0): ?>
                                            <span class="review-popup">
                                                <?php $ri = 1; foreach ($allReviews as $rv): ?>
                                                    <div class="rv">
                                                        <div class="rv-name">REVIEWER <?php echo h($ri); ?>: <?php echo h($rv['reviewer_name']); ?></div>
                                                        <div class="rv-comment">SCORE: <?php echo h($rv['score']); ?>/100</div>
                                                        <?php if ($rv['comment']): ?>
                                                            <div class="rv-comment">COMMENT: <?php echo nl2br(h($rv['comment'])); ?></div>
                                                        <?php endif; ?>
                                                    </div>
                                                <?php $ri++; endforeach; ?>
                                            </span>
                                        <?php endif; ?>
                                    </span>
                                </td>
                                <td><strong><?php echo h($cs['title'] ?? ''); ?></strong><?php if (!empty($cs['file'])): ?><br><a href="?download_contest=<?php echo h($cs['id']); ?>" target="_blank" class="small">PDF</a><?php endif; ?></td>
                                <td><?php echo $existingFs ? '<span class="score-badge">' . h($existingFs['final_score']) . '</span>' : '<span class="small">Not set</span>'; ?></td>
                                <td>
                                    <button type="button" onclick="document.getElementById('<?php echo $modalId; ?>').style.display='block'">SCORE</button>
                                    <div id="<?php echo $modalId; ?>" class="score-modal">
                                        <div class="score-modal-content">
                                            <button type="button" class="score-modal-close" onclick="this.parentElement.parentElement.style.display='none'">&times;</button>
                                            <h3>Score: <?php echo h($cs['user_name']); ?></h3>
                                            <p class="small"><?php echo h($cs['title'] ?? ''); ?></p>
                                            <?php if (count($allReviews) > 0): ?>
                                                <div style="border:1px solid var(--line);padding:8px;margin:10px 0;background:#0d0c09">
                                                    <?php $ri = 1; foreach ($allReviews as $rv): ?>
                                                        <div class="small"><strong>REVIEWER <?php echo h($ri); ?> (<?php echo h($rv['reviewer_name']); ?>):</strong> <?php echo h($rv['score']); ?>/100</div>
                                                        <?php if ($rv['comment']): ?><div class="small" style="color:var(--muted);margin-bottom:4px"><?php echo nl2br(h($rv['comment'])); ?></div><?php endif; ?>
                                                    <?php $ri++; endforeach; ?>
                                                </div>
                                            <?php endif; ?>
                                            <form method="post" action="">
                                                <input type="hidden" name="csrf" value="<?php echo h($_SESSION['csrf']); ?>">
                                                <input type="hidden" name="action" value="submit_contest_final_score">
                                                <input type="hidden" name="contest_submission_id" value="<?php echo h($cs['id']); ?>">
                                                <label>Final Score (0-100)
                                                    <input name="final_score" type="number" min="0" max="100" value="<?php echo $existingFs ? h($existingFs['final_score']) : '80'; ?>" required>
                                                </label>
                                                <button type="submit">Submit Score</button>
                                            </form>
                                        </div>
                                    </div>
                                </td>
                            </tr>
                        <?php endforeach; ?>
                        </tbody>
                    </table>
                <?php endif; ?>
            </section>

        <?php elseif ($contestTab === 'manage' && $currentUser && $currentUser['role'] === 'admin'): ?>
            <div class="grid">
                <section class="panel span-6">
                    <h3>Contest Controls</h3>
                    <?php if ($contest['status'] === 'pending'): ?>
                        <form method="post">
                            <input type="hidden" name="csrf" value="<?php echo h($_SESSION['csrf']); ?>">
                            <input type="hidden" name="action" value="start_contest">
                            <input type="hidden" name="contest_id" value="<?php echo h($contestId); ?>">
                            <button type="submit">Start Contest</button>
                        </form>
                    <?php endif; ?>
                    <?php if ($contest['status'] === 'active'): ?>
                        <form method="post">
                            <input type="hidden" name="csrf" value="<?php echo h($_SESSION['csrf']); ?>">
                            <input type="hidden" name="action" value="end_contest">
                            <input type="hidden" name="contest_id" value="<?php echo h($contestId); ?>">
                            <button type="submit">End Contest</button>
                        </form>
                    <?php endif; ?>
                    <?php if ($contest['status'] === 'ended'): ?>
                        <p class="small">This contest has ended.</p>
                    <?php endif; ?>
                </section>
                <section class="panel span-12" style="margin-top:14px">
                    <h3>Participants</h3>
                    <?php $activeParticipants = array_filter($contestSubmissions, fn($cs) => !isBannedFromContest($contest, (int)$cs['user_id'])); ?>
                    <?php if (count($activeParticipants) === 0): ?>
                        <p class="small">No active participants.</p>
                    <?php else: ?>
                        <table>
                            <thead><tr><th>User</th><th>Title</th><th>Submitted</th><th>Reviews</th><th>Final Score</th><th></th></tr></thead>
                            <tbody>
                            <?php foreach ($activeParticipants as $cs):
                                $partReviews = contestReviewsForSubmission($store, (int)$cs['id']);
                                $partFs = contestFinalScoreForSubmission($store, (int)$cs['id']);
                            ?>
                                <tr>
                                    <td><?php echo h($cs['user_name']); ?></td>
                                    <td><strong><?php echo h($cs['title'] ?? ''); ?></strong><?php if (!empty($cs['file'])): ?><br><a href="?download_contest=<?php echo h($cs['id']); ?>" target="_blank" class="small">PDF</a><?php endif; ?></td>
                                    <td><span class="small"><?php echo h($cs['submitted_at']); ?></span></td>
                                    <td><?php echo count($partReviews) > 0 ? h(count($partReviews)) : '<span class="small">0</span>'; ?></td>
                                    <td><?php echo $partFs ? '<span class="score-badge">' . h($partFs['final_score']) . '</span>' : '<span class="small">Not set</span>'; ?></td>
                                    <td>
                                        <form method="post" style="display:inline">
                                            <input type="hidden" name="csrf" value="<?php echo h($_SESSION['csrf']); ?>">
                                            <input type="hidden" name="action" value="ban_from_contest">
                                            <input type="hidden" name="contest_id" value="<?php echo h($contestId); ?>">
                                            <input type="hidden" name="user_id" value="<?php echo h($cs['user_id']); ?>">
                                            <button type="submit">Block</button>
                                        </form>
                                    </td>
                                </tr>
                            <?php endforeach; ?>
                            </tbody>
                        </table>
                    <?php endif; ?>
                </section>
                <?php $blockedParticipants = array_filter($contestSubmissions, fn($cs) => isBannedFromContest($contest, (int)$cs['user_id'])); ?>
                <?php if (count($blockedParticipants) > 0): ?>
                <section class="panel span-12" style="margin-top:14px">
                    <h3>Blocked Participants</h3>
                    <p class="small">Blocked participants are hidden from the leaderboard.</p>
                    <table>
                        <thead><tr><th>User</th><th>Title</th><th>Submitted</th><th>Final Score</th><th></th></tr></thead>
                        <tbody>
                        <?php foreach ($blockedParticipants as $cs):
                            $bpFs = contestFinalScoreForSubmission($store, (int)$cs['id']);
                        ?>
                            <tr>
                                <td><?php echo h($cs['user_name']); ?></td>
                                <td><strong><?php echo h($cs['title'] ?? ''); ?></strong><?php if (!empty($cs['file'])): ?><br><a href="?download_contest=<?php echo h($cs['id']); ?>" target="_blank" class="small">PDF</a><?php endif; ?></td>
                                <td><span class="small"><?php echo h($cs['submitted_at']); ?></span></td>
                                <td><?php echo $bpFs ? '<span class="score-badge">' . h($bpFs['final_score']) . '</span>' : '<span class="small">Not set</span>'; ?></td>
                                <td>
                                    <form method="post" style="display:inline">
                                        <input type="hidden" name="csrf" value="<?php echo h($_SESSION['csrf']); ?>">
                                        <input type="hidden" name="action" value="unban_from_contest">
                                        <input type="hidden" name="contest_id" value="<?php echo h($contestId); ?>">
                                        <input type="hidden" name="user_id" value="<?php echo h($cs['user_id']); ?>">
                                        <button type="submit">Un-block</button>
                                    </form>
                                </td>
                            </tr>
                        <?php endforeach; ?>
                        </tbody>
                    </table>
                </section>
                <?php endif; ?>
            </div>
        <?php endif; ?>
        <?php endif; ?>
    <?php elseif ($isSetup): ?>
        <fieldset>
            <h2>First Start Admin Setup</h2>
            <form method="post">
                <input type="hidden" name="action" value="setup_admin">
                <label>Admin Name <input name="name" required maxlength="120"></label>
                <label>Admin Email <input name="email" type="email" required maxlength="160"></label>
                <label>Admin Password <input name="password" type="password" required minlength="8"></label>
                <button type="submit">Create Real Admin</button>
            </form>
        </fieldset>
    <?php elseif ($needsLogin): ?>
        <div class="grid">
            <fieldset class="span-6">
                <legend>Login</legend>
                <form method="post">
                    <input type="hidden" name="csrf" value="<?php echo h($_SESSION['csrf']); ?>">
                    <input type="hidden" name="action" value="login">
                    <label>Email <input name="email" type="email" required></label>
                    <label>Password <input name="password" type="password" required></label>
                    <button type="submit">Enter Ledger</button>
                </form>
            </fieldset>
            <fieldset class="span-6">
                <legend>Register As Submitter</legend>
                <form method="post">
                    <input type="hidden" name="csrf" value="<?php echo h($_SESSION['csrf']); ?>">
                    <input type="hidden" name="action" value="register_submitter">
                    <label>Name <input name="name" required maxlength="120"></label>
                    <label>Email <input name="email" type="email" required maxlength="160"></label>
                    <label>Affiliation <input name="affiliation" maxlength="180"></label>
                    <label>Password <input name="password" type="password" required minlength="8"></label>
                    <button type="submit">Create Submitter Account</button>
                </form>
            </fieldset>
        </div>
    <?php else: ?>
        <section class="stats" aria-label="Editorial counters">
            <div class="stat"><strong><?php echo h($counts['triage']); ?></strong>Needs Triage</div>
            <div class="stat"><strong><?php echo h($counts['underReview']); ?></strong>Pending Reviews</div>
            <div class="stat"><strong><?php echo h($counts['pendingReviews']); ?></strong>Pending Reviews</div>
            <div class="stat"><strong><?php echo h($counts['decided']); ?></strong>Decisions</div>
        </section>

        <?php if ($view === 'admin' && $currentUser['role'] === 'admin'): ?>
            <div class="grid">
                <fieldset class="span-4">
                    <legend>Create User</legend>
                    <form method="post">
                        <input type="hidden" name="csrf" value="<?php echo h($_SESSION['csrf']); ?>">
                        <input type="hidden" name="action" value="create_user">
                        <label>Name <input name="name" required maxlength="120"></label>
                        <label>Email <input name="email" type="email" required maxlength="160"></label>
                        <label>Role
                            <select name="role">
                                <option>editor</option>
                                <option>reviewer</option>
                                <option>submitter</option>
                            </select>
                        </label>
                        <label>Expertise <input name="expertise" maxlength="180"></label>
                        <label>Password <input name="password" type="password" required minlength="8"></label>
                        <button type="submit">Create Account</button>
                    </form>
                </fieldset>
                <section class="panel span-8">
                    <h2>User Registry</h2>
                    <table>
                        <thead><tr><th>Name</th><th>Email</th><th>Role</th><th>Expertise</th></tr></thead>
                        <tbody>
                        <?php foreach ($store['users'] as $user): ?>
                            <tr><td><?php echo h($user['name']); ?></td><td><?php echo h($user['email']); ?></td><td><?php echo h($user['role']); ?></td><td><?php echo h($user['expertise']); ?></td></tr>
                        <?php endforeach; ?>
                        </tbody>
                    </table>
                </section>
            </div>
            <div class="grid" style="margin-top:14px">
                <fieldset class="span-4">
                    <legend>Create Contest</legend>
                    <form method="post">
                        <input type="hidden" name="csrf" value="<?php echo h($_SESSION['csrf']); ?>">
                        <input type="hidden" name="action" value="create_contest">
                        <label>Contest Name <input name="name" required maxlength="120"></label>
                        <label>Description <textarea name="description" required></textarea></label>
                        <label>Deadline <input name="deadline" type="date" required></label>
                        <button type="submit">Create Contest</button>
                    </form>
                </fieldset>
                <section class="panel span-8">
                    <h2>Contest Manager</h2>
                    <?php if (count($store['contests']) === 0): ?>
                        <p class="small">No contests created yet.</p>
                    <?php else: ?>
                        <table>
                            <thead><tr><th>Name</th><th>Status</th><th>Deadline</th><th>Actions</th></tr></thead>
                            <tbody>
                            <?php foreach (array_reverse($store['contests']) as $contest): ?>
                                <tr>
                                    <td><strong><?php echo h($contest['name']); ?></strong></td>
                                    <td><?php echo statusBadge(ucfirst($contest['status'])); ?></td>
                                    <td><span class="small"><?php echo h($contest['deadline']); ?></span></td>
                                    <td>
                                        <?php if ($contest['status'] === 'pending'): ?>
                                            <form method="post" style="display:inline">
                                                <input type="hidden" name="csrf" value="<?php echo h($_SESSION['csrf']); ?>">
                                                <input type="hidden" name="action" value="start_contest">
                                                <input type="hidden" name="contest_id" value="<?php echo h($contest['id']); ?>">
                                                <button type="submit">Start</button>
                                            </form>
                                        <?php endif; ?>
                                        <?php if ($contest['status'] === 'active'): ?>
                                            <form method="post" style="display:inline">
                                                <input type="hidden" name="csrf" value="<?php echo h($_SESSION['csrf']); ?>">
                                                <input type="hidden" name="action" value="end_contest">
                                                <input type="hidden" name="contest_id" value="<?php echo h($contest['id']); ?>">
                                                <button type="submit">End</button>
                                            </form>
                                        <?php endif; ?>
                                        <a href="?view=contest&contest_id=<?php echo h($contest['id']); ?>" target="_blank" style="font-size:13px">Manage</a>
                                    </td>
                                </tr>
                                <?php if ($contest['status'] !== 'pending'): ?>
                                    <tr>
                                        <td colspan="4" style="padding-left:20px">
                                            <span class="small">Banned users: </span>
                                            <?php if (count($contest['banned_user_ids'] ?? []) === 0): ?>
                                                <span class="small">None</span>
                                            <?php else: ?>
                                                <?php foreach ($contest['banned_user_ids'] as $bid): ?>
                                                    <?php $bu = findById($store['users'], (int)$bid); ?>
                                                    <span class="small" style="border:1px solid var(--danger);padding:1px 4px;margin:0 2px">
                                                        <?php echo h($bu['name'] ?? 'User#' . $bid); ?>
                                                        <form method="post" style="display:inline">
                                                            <input type="hidden" name="csrf" value="<?php echo h($_SESSION['csrf']); ?>">
                                                            <input type="hidden" name="action" value="unban_from_contest">
                                                            <input type="hidden" name="contest_id" value="<?php echo h($contest['id']); ?>">
                                                            <input type="hidden" name="user_id" value="<?php echo h($bid); ?>">
                                                            <button type="submit" style="font-size:11px;padding:1px 4px">X</button>
                                                        </form>
                                                    </span>
                                                <?php endforeach; ?>
                                            <?php endif; ?>
                                        </td>
                                    </tr>
                                <?php endif; ?>
                            <?php endforeach; ?>
                            </tbody>
                        </table>
                    <?php endif; ?>
                </section>
            </div>
        <?php endif; ?>

        <?php if ($view === 'editor' && in_array($currentUser['role'], ['admin', 'editor'], true)): ?>
            <?php
            $triageSubmissions = array_values(array_filter($submissions, fn(array $s): bool => $s['status'] === 'Needs Editor Triage'));
            $allSubmissions = $submissions;
            ?>
            <div class="grid">
                <section class="panel span-8">
                    <div class="dossier-toolbar">
                        <h2 style="margin:0">Editor Command Table</h2>
                        <div class="dossier-search-wrap">
                            <input
                                type="search"
                                id="cmdSearch"
                                placeholder="Search manuscripts..."
                                autocomplete="off"
                                oninput="cmdFilter(this.value)"
                            >
                            <span id="cmdCount" class="small"><?php echo count($triageSubmissions); ?> manuscripts</span>
                        </div>
                    </div>
                    <table>
                        <thead><tr><th>Code</th><th>Manuscript</th><th>Status</th><th>Priority</th><th>Quick Assign</th></tr></thead>
                        <tbody id="cmdTableBody">
                        <?php foreach ($triageSubmissions as $submission): ?>
                            <?php
                            $assignedCount = count(array_filter($store['reviews'], fn($r) => (int)$r['submission_id'] === (int)$submission['id']));
                            ?>
                            <tr data-search="<?php echo h(strtolower($submission['tracking_code'] . ' ' . $submission['title'] . ' ' . $submission['author_name'] . ' ' . $submission['section'] . ' ' . $submission['status'])); ?>">
                                <td><?php echo h($submission['tracking_code']); ?></td>
                                <td>
                                    <strong><?php echo h($submission['title']); ?></strong><br>
                                    <span class="small"><?php echo h($submission['section']); ?> by <?php echo h($submission['author_name']); ?></span><br>
                                    <?php echo fileLinks($submission); ?>
                                    <?php if ($assignedCount > 0): ?>
                                        <br><span class="small"><?php echo h($assignedCount); ?> reviewer(s) assigned</span>
                                    <?php endif; ?>
                                </td>
                                <td><?php echo statusBadge($submission['status']); ?></td>
                                <td><?php echo h($submission['priority']); ?></td>
                                <td>
                                    <?php if (count($reviewers) > 0): ?>
                                        <form method="post" class="inline-form">
                                            <input type="hidden" name="csrf" value="<?php echo h($_SESSION['csrf']); ?>">
                                            <input type="hidden" name="action" value="assign_review">
                                            <input type="hidden" name="submission_id" value="<?php echo h($submission['id']); ?>">
                                            <select name="reviewer_id" aria-label="Reviewer">
                                                <?php foreach ($reviewers as $reviewer): ?>
                                                    <option value="<?php echo h($reviewer['id']); ?>"><?php echo h($reviewer['name']); ?> - <?php echo h($reviewer['expertise']); ?></option>
                                                <?php endforeach; ?>
                                            </select>
                                            <button type="submit">Dispatch</button>
                                        </form>
                                    <?php else: ?>
                                        <span class="small">No reviewers yet. Admin must create reviewer accounts.</span>
                                    <?php endif; ?>
                                </td>
                            </tr>
                        <?php endforeach; ?>
                        <?php if (count($triageSubmissions) === 0): ?><tr><td colspan="5">No manuscripts need triage.</td></tr><?php endif; ?>
                        </tbody>
                    </table>
                    <p id="cmdNoResults" class="dossier-empty" style="display:none">No manuscripts match your search.</p>
                </section>
                <section class="panel span-4">
                    <h2>Decision Vault</h2>
                    <form method="post">
                        <input type="hidden" name="csrf" value="<?php echo h($_SESSION['csrf']); ?>">
                        <input type="hidden" name="action" value="record_decision">
                        <label>Manuscript
                            <input
                                type="search"
                                id="vaultSearch"
                                placeholder="Search manuscript..."
                                autocomplete="off"
                                oninput="vaultFilter(this.value)"
                                style="margin-bottom:4px"
                            >
                            <!-- FIX: Show ALL submissions in decision vault, not just triage -->
                            <select name="submission_id" id="vaultSelect" size="4" style="height:auto">
                                <?php foreach ($allSubmissions as $submission): ?>
                                    <option value="<?php echo h($submission['id']); ?>" data-search="<?php echo h(strtolower($submission['tracking_code'] . ' ' . $submission['title'] . ' ' . $submission['author_name'])); ?>"><?php echo h($submission['tracking_code']); ?> - <?php echo h($submission['title']); ?></option>
                                <?php endforeach; ?>
                            </select>
                        </label>
                        <label>Decision
                            <select name="decision">
                                <option>Accept</option><option>Minor Revision</option><option>Major Revision</option><option>Revise and Resubmit</option><option>Reject</option>
                            </select>
                        </label>
                        <label>Editor Note <textarea name="note"></textarea></label>
                        <button type="submit" <?php echo count($submissions) === 0 ? 'disabled' : ''; ?>>Seal Decision</button>
                    </form>
                </section>
                <fieldset class="span-12">
                    <legend>Reviewer Task Assignment</legend>
                    <form method="post">
                        <input type="hidden" name="csrf" value="<?php echo h($_SESSION['csrf']); ?>">
                        <input type="hidden" name="action" value="assign_review">
                        <div class="grid">
                            <label class="span-6">Manuscript
                                <!-- FIX: Show Needs Triage manuscripts in assignment dropdown -->
                                <select name="submission_id" required>
                                    <?php foreach ($triageSubmissions as $submission): ?>
                                        <option value="<?php echo h($submission['id']); ?>"><?php echo h($submission['tracking_code']); ?> - <?php echo h($submission['title']); ?></option>
                                    <?php endforeach; ?>
                                    <?php if (count($triageSubmissions) === 0): ?><option disabled>No manuscripts in triage</option><?php endif; ?>
                                </select>
                            </label>
                            <label class="span-6">Reviewer
                                <select name="reviewer_id" required>
                                    <?php foreach ($reviewers as $reviewer): ?>
                                        <option value="<?php echo h($reviewer['id']); ?>"><?php echo h($reviewer['name']); ?> - <?php echo h($reviewer['expertise']); ?></option>
                                    <?php endforeach; ?>
                                </select>
                            </label>
                            <label class="span-4">Due Date
                                <input name="due_at" type="date" value="<?php echo h(date('d-m-Y', strtotime('+14 days'))); ?>" required>
                            </label>
                            <label class="span-8">Reviewer Task
                                <textarea name="task_note" required>Evaluate methods, novelty, reproducibility, ethical concerns, and suitability for BHSJCS.</textarea>
                            </label>
                        </div>
                        <button type="submit" <?php echo count($triageSubmissions) === 0 || count($reviewers) === 0 ? 'disabled' : ''; ?>>Assign Review Task</button>
                        <?php if (count($reviewers) === 0): ?><span class="small"> Create reviewer accounts before assigning tasks.</span><?php endif; ?>
                    </form>
                </fieldset>

                <?php
                $submissionsWithReviews = array_filter($submissions, function(array $sub) use ($store): bool {
                    return count(reviewsForSubmission($store, (int) $sub['id'])) > 0;
                });
                ?>
                <section class="panel span-12">
                    <div class="dossier-toolbar">
                        <h2 style="margin:0">Review Dossier</h2>
                        <div class="dossier-search-wrap">
                            <input
                                type="search"
                                id="dossierSearch"
                                placeholder="Search to reveal reviews..."
                                autocomplete="off"
                                oninput="dossierFilter(this.value)"
                            >
                            <span id="dossierCount" class="small">Type to search reviews</span>
                        </div>
                    </div>
                    <p id="dossierNoResults" class="dossier-empty" style="display:none">No results match your search.</p>
                    <?php if (count($submissionsWithReviews) === 0): ?>
                        <p class="dossier-empty">No reviews have been assigned yet. Use the Reviewer Task Assignment above to dispatch reviewers.</p>
                    <?php else: ?>
                        <?php foreach ($submissionsWithReviews as $sub): ?>
                            <?php
                            $subReviews = reviewsForSubmission($store, (int) $sub['id']);
                            $completedCount = count(array_filter($subReviews, fn($r) => !empty($r['completed_at'])));
                            $totalCount = count($subReviews);
                            $subSearchText = strtolower(
                                $sub['tracking_code'] . ' ' . $sub['title'] . ' ' .
                                $sub['author_name'] . ' ' . $sub['section'] . ' ' . $sub['status']
                            );
                            ?>
                            <div class="dossier-submission" data-search="<?php echo h($subSearchText); ?>">
                                <div class="dossier-header">
                                    <h3><?php echo h($sub['tracking_code']); ?> &mdash; <?php echo h($sub['title']); ?></h3>
                                    <span class="small"><?php echo h($sub['section']); ?> &middot; <?php echo h($sub['author_name']); ?></span>
                                    <?php echo statusBadge($sub['status']); ?>
                                    <span class="small"><?php echo h($completedCount); ?>/<?php echo h($totalCount); ?> reviews filed</span>
                                </div>
                                <div class="dossier-reviews">
                                    <?php foreach ($subReviews as $rev): ?>
                                        <?php
                                        $isPending = empty($rev['completed_at']);
                                        $cardSearchText = strtolower(
                                            $rev['_reviewer_name'] . ' ' . $rev['_reviewer_expertise'] . ' ' .
                                            $rev['recommendation'] . ' ' .
                                            ($rev['comments_to_editor'] ?? '') . ' ' .
                                            ($rev['comments_to_author'] ?? '') . ' ' .
                                            ($isPending ? 'pending awaiting' : 'filed completed') . ' ' .
                                            $sub['tracking_code'] . ' ' . $sub['title']
                                        );
                                        ?>
                                        <div class="review-card <?php echo $isPending ? 'review-pending' : ''; ?>" data-search="<?php echo h($cardSearchText); ?>">
                                            <div class="review-card-header">
                                                <div class="review-card-reviewer">
                                                    <?php echo h($rev['_reviewer_name']); ?>
                                                    <?php if ($rev['_reviewer_expertise'] !== ''): ?>
                                                        <span><?php echo h($rev['_reviewer_expertise']); ?></span>
                                                    <?php endif; ?>
                                                </div>
                                                <div class="review-card-meta">
                                                    <?php echo statusBadge($rev['recommendation']); ?>
                                                    <?php if (!$isPending): ?>
                                                        <br><?php echo h($rev['completed_at']); ?>
                                                    <?php else: ?>
                                                        <br>Due: <?php echo h($rev['due_at']); ?>
                                                    <?php endif; ?>
                                                </div>
                                            </div>
                                            <?php if (!$isPending): ?>
                                                <div>
                                                    <span class="small">Confidence: </span>
                                                    <span class="confidence-dots" title="Confidence <?php echo h($rev['confidence']); ?>/5">
                                                        <?php for ($dot = 1; $dot <= 5; $dot++): ?>
                                                            <span class="<?php echo $dot <= (int)$rev['confidence'] ? 'filled' : ''; ?>"></span>
                                                        <?php endfor; ?>
                                                    </span>
                                                </div>
                                                <?php if (trim((string)($rev['comments_to_editor'] ?? '')) !== ''): ?>
                                                    <div class="review-card-section">
                                                        <div class="review-card-section-label">Confidential to Editor</div>
                                                        <p><?php echo nl2br(h($rev['comments_to_editor'])); ?></p>
                                                    </div>
                                                <?php endif; ?>
                                                <?php if (trim((string)($rev['comments_to_author'] ?? '')) !== ''): ?>
                                                    <div class="review-card-section">
                                                        <div class="review-card-section-label">Comments to Author</div>
                                                        <p><?php echo nl2br(h($rev['comments_to_author'])); ?></p>
                                                    </div>
                                                <?php endif; ?>
                                                <?php if (trim((string)($rev['comments_to_editor'] ?? '')) === '' && trim((string)($rev['comments_to_author'] ?? '')) === ''): ?>
                                                    <div class="review-card-section">
                                                        <span class="small">Review filed with no written comments.</span>
                                                    </div>
                                                <?php endif; ?>
                                            <?php else: ?>
                                                <div class="review-card-section">
                                                    <span class="small">Awaiting reviewer response.</span>
                                                </div>
                                            <?php endif; ?>
                                        </div>
                                    <?php endforeach; ?>
                                </div>
                            </div>
                        <?php endforeach; ?>
                    <?php endif; ?>
                </section>
            </div>
        <?php endif; ?>

        <?php if ($view === 'submitter' && in_array($currentUser['role'], ['admin', 'submitter'], true)): ?>
            <div class="grid">
                <fieldset class="span-6">
                    <legend>New Manuscript</legend>
                    <form method="post" enctype="multipart/form-data">
                        <input type="hidden" name="csrf" value="<?php echo h($_SESSION['csrf']); ?>">
                        <input type="hidden" name="action" value="create_submission">
                        <label>Title <input name="title" required maxlength="180"></label>
                        <label>Section
                            <select name="section">
                                <option>Original Research</option><option>Methods Note</option><option>Replication Report</option><option>Dataset Report</option><option>Editorial</option>
                            </select>
                        </label>
                        <label>Priority
                            <select name="priority"><option value="1">1 - Urgent</option><option value="2">2 - High</option><option value="3" selected>3 - Normal</option><option value="4">4 - Low</option></select>
                        </label>
                        <label>Abstract <textarea name="abstract" required></textarea></label>
                        <label>Manuscript PDF <input name="manuscript_pdf" type="file" accept="application/pdf,.pdf" required></label>
                        <label>LaTeX Source <input name="latex_file" type="file" accept=".tex,text/plain" required></label>
                        <label>Supplementary TXT <input name="supplementary_txt" type="file" accept=".txt,text/plain" required></label>
                        <button type="submit">Submit Manuscript</button>
                    </form>
                </fieldset>
                <section class="panel span-6">
                    <h2>Author Ledger</h2>
                    <table>
                        <thead><tr><th>Code</th><th>Title</th><th>Status</th></tr></thead>
                        <tbody>
                        <?php foreach ($submissions as $submission): ?>
                            <?php if ($currentUser['role'] === 'admin' || (int) $submission['author_id'] === (int) $currentUser['id']): ?>
                                <tr>
                                    <td><?php echo h($submission['tracking_code']); ?></td>
                                    <td><?php echo h($submission['title']); ?><br><?php echo fileLinks($submission); ?><?php echo authorFeedback($store, $submission); ?></td>
                                    <td><?php echo statusBadge($submission['status']); ?></td>
                                </tr>
                            <?php endif; ?>
                        <?php endforeach; ?>
                        </tbody>
                    </table>
                </section>
            </div>
        <?php endif; ?>

        <?php if ($view === 'reviewer' && in_array($currentUser['role'], ['admin', 'reviewer'], true)): ?>
            <section class="panel">
                <h2>Reviewer Workbench</h2>
                <?php
               
                $myReviews = array_filter($reviews, function(array $review) use ($currentUser): bool {
                    if ($currentUser['role'] === 'reviewer' && (int)$review['reviewer_id'] !== (int)$currentUser['id']) {
                        return false;
                    }
                    return true;
                });
                $hasFiledReviews = count(array_filter($myReviews, fn($r) => !empty($r['completed_at']))) > 0;
                ?>
                <?php if ($hasFiledReviews): ?>
                    <p class="small" style="border:1px solid var(--accent);padding:6px 10px;margin-bottom:10px;color:var(--accent)">
                        &#10003; Filed reviews stay visible below for reference. Only the editor can change a manuscript's status.
                    </p>
                <?php endif; ?>
                <table>
                    <thead><tr><th>Manuscript</th><th>Task</th><th>Due</th><th>Recommendation</th><th>File Review</th></tr></thead>
                    <tbody>
                    <?php foreach ($myReviews as $review): ?>
                        <?php $submission = findById($store['submissions'], (int) $review['submission_id']); ?>
                        <?php if (!$submission) { continue; } ?>
                        <?php $isFiled = !empty($review['completed_at']); ?>
                        <tr class="<?php echo $isFiled ? 'review-row-filed' : ''; ?>">
                            <td>
                                <strong><?php echo h($submission['tracking_code']); ?></strong><br>
                                <?php echo h($submission['title']); ?><br>
                                <?php echo fileLinks($submission); ?><br>
                                <?php echo statusBadge($submission['status']); ?>
                            </td>
                            <td><?php echo h($review['task_note'] ?? 'Evaluate methods, novelty, reproducibility, and suitability for BHSJCS.'); ?></td>
                            <td><?php echo h($review['due_at']); ?></td>
                            <td>
                                <?php echo statusBadge($review['recommendation']); ?>
                                <?php if ($isFiled): ?>
                                    <br><span class="small">Filed: <?php echo h($review['completed_at']); ?></span>
                                <?php endif; ?>
                            </td>
                            <td>
                                <?php if ($isFiled): ?>
                                    <span class="filed-notice">&#10003; Review filed</span><br>
                                    <span class="small">Awaiting editor decision. Your job here is done.</span>
                                    <?php if (trim((string)($review['comments_to_author'] ?? '')) !== ''): ?>
                                        <br><br><span class="small">Your author comments:<br><?php echo nl2br(h(mb_substr($review['comments_to_author'], 0, 140))); ?><?php echo mb_strlen($review['comments_to_author']) > 140 ? '&hellip;' : ''; ?></span>
                                    <?php endif; ?>
                                <?php else: ?>
                                    <form method="post">
                                        <input type="hidden" name="csrf" value="<?php echo h($_SESSION['csrf']); ?>">
                                        <input type="hidden" name="action" value="file_review">
                                        <input type="hidden" name="review_id" value="<?php echo h($review['id']); ?>">
                                        <label>Recommendation
                                            <select name="recommendation"><option>Accept</option><option>Minor Revision</option><option>Major Revision</option><option>Reject</option></select>
                                        </label>
                                        <label>Confidence
                                            <select name="confidence"><option value="1">1</option><option value="2">2</option><option value="3" selected>3</option><option value="4">4</option><option value="5">5</option></select>
                                        </label>
                                        <label>Confidential Editor Comments <textarea name="comments_to_editor"></textarea></label>
                                        <label>Comments To Author <textarea name="comments_to_author"></textarea></label>
                                        <button type="submit">File Review</button>
                                    </form>
                                <?php endif; ?>
                            </td>
                        </tr>
                    <?php endforeach; ?>
                    <?php if (count($myReviews) === 0): ?><tr><td colspan="5">No review assignments yet.</td></tr><?php endif; ?>
                    </tbody>
                </table>
            </section>
        <?php endif; ?>

        <section class="grid" style="margin-top:14px">
            <section class="panel span-6">
                <h2>Decision History</h2>
                <table>
                    <thead><tr><th>When</th><th>Decision</th><th>Manuscript</th></tr></thead>
                    <tbody>
                    <?php foreach ($decisions as $decision): ?>
                        <?php $submission = findById($store['submissions'], (int) $decision['submission_id']); ?>
                        <tr><td><?php echo h($decision['created_at']); ?></td><td><?php echo statusBadge($decision['decision']); ?></td><td><?php echo h($submission['tracking_code'] ?? 'Unknown'); ?> - <?php echo h($submission['title'] ?? 'Missing manuscript'); ?></td></tr>
                    <?php endforeach; ?>
                    <?php if (count($decisions) === 0): ?><tr><td colspan="3">No decisions sealed yet.</td></tr><?php endif; ?>
                    </tbody>
                </table>
            </section>
            <?php if ($currentUser['role'] !== 'submitter'): ?>
                <section class="panel span-6">
                    <h2>Audit Crypt</h2>
                    <table>
                        <thead><tr><th>Time</th><th>Actor</th><th>Event</th></tr></thead>
                        <tbody>
                        <?php foreach ($log as $entry): ?>
                            <?php $submission = $entry['submission_id'] ? findById($store['submissions'], (int) $entry['submission_id']) : null; ?>
                            <tr><td><?php echo h($entry['created_at']); ?></td><td><?php echo h($entry['actor']); ?></td><td><?php echo h(($submission ? $submission['tracking_code'] . ': ' : '') . $entry['event']); ?></td></tr>
                        <?php endforeach; ?>
                        <?php if (count($log) === 0): ?><tr><td colspan="3">No audit entries yet.</td></tr><?php endif; ?>
                        </tbody>
                    </table>
                </section>
            <?php endif; ?>
        </section>
    <?php endif; ?>
</main>

<footer>
   <marquee>Copyright(c), Afif Ali Saadman, Easy Editorial Management Project(EEEM) </marquee>
</footer>
<script>
function cmdFilter(query) {
    var q = query.trim().toLowerCase();
    var rows = document.querySelectorAll('#cmdTableBody tr[data-search]');
    var countEl = document.getElementById('cmdCount');
    var noResults = document.getElementById('cmdNoResults');
    var visible = 0;

    if (q === '') {
        rows.forEach(function(row) { row.style.display = ''; });
        countEl.textContent = rows.length + ' manuscripts';
        if (noResults) noResults.style.display = 'none';
        return;
    }

    rows.forEach(function(row) {
        var hit = (row.dataset.search || '').indexOf(q) !== -1;
        row.style.display = hit ? '' : 'none';
        if (hit) visible++;
    });

    countEl.textContent = visible + ' of ' + rows.length + ' manuscripts';
    if (noResults) noResults.style.display = (visible === 0) ? '' : 'none';
}

function vaultFilter(query) {
    var q = query.trim().toLowerCase();
    var options = document.querySelectorAll('#vaultSelect option');

    options.forEach(function(opt) {
        var hit = q === '' || (opt.dataset.search || '').indexOf(q) !== -1;
        opt.style.display = hit ? '' : 'none';
    });

    var firstVisible = null;
    options.forEach(function(opt) {
        if (!firstVisible && opt.style.display !== 'none') firstVisible = opt;
    });
    if (firstVisible) firstVisible.selected = true;
}

function dossierFilter(query) {
    var q = query.trim().toLowerCase();
    var blocks = document.querySelectorAll('.dossier-submission');
    var countEl = document.getElementById('dossierCount');
    var noResults = document.getElementById('dossierNoResults');
    var visibleBlocks = 0;
    var visibleCards = 0;
    var totalCards = document.querySelectorAll('.review-card[data-search]').length;

    if (q === '') {
        blocks.forEach(function(block) {
            block.style.display = 'none';
            block.querySelectorAll('.review-card').forEach(function(card) {
                card.style.display = '';
                card.classList.remove('search-match-card');
            });
        });
        countEl.textContent = 'Type to search reviews';
        if (noResults) noResults.style.display = 'none';
        return;
    }

    blocks.forEach(function(block) {
        var cards = block.querySelectorAll('.review-card');
        var blockText = (block.dataset.search || '');
        var anyCardVisible = false;

        cards.forEach(function(card) {
            var hit = (card.dataset.search || '').indexOf(q) !== -1;
            card.style.display = hit ? '' : 'none';
            card.classList.toggle('search-match-card', hit);
            if (hit) { anyCardVisible = true; visibleCards++; }
        });

        if (!anyCardVisible && blockText.indexOf(q) !== -1) {
            cards.forEach(function(card) {
                card.style.display = '';
                visibleCards++;
            });
            anyCardVisible = true;
        }

        block.style.display = anyCardVisible ? 'block' : 'none';
        if (anyCardVisible) visibleBlocks++;
    });

    countEl.textContent = visibleCards + ' of ' + totalCards + ' reviews';
    if (noResults) noResults.style.display = (visibleBlocks === 0) ? '' : 'none';
}
</script>
</body>
</html>
"""

data = data.replace("__version__", str(version))
data = data.replace("__name__", name)
data = data.replace("__short_name__", short_name)
data = data.replace("__timezone__",timezone)


with open("index.php", 'w', encoding='utf-8') as file:
            file.write(data)
print(f"Successfully wrote to index.php.")
