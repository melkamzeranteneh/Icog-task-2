# Smoke-test script for the backend APIs (PowerShell)
# Usage: run this while the Flask backend is running (python app_flask.py)

$base = 'http://127.0.0.1:8000'

Write-Host "Posting sample intake..."
$body = @{ title = 'I enjoy hiking and photography'; description = 'I like taking photos on trails and learning editing' } | ConvertTo-Json -Depth 5
try {
    $resp = Invoke-RestMethod -Uri "$base/intake" -Method Post -Body $body -ContentType 'application/json'
    Write-Host "Intake response:`n" ($resp | ConvertTo-Json -Depth 5)
} catch {
    Write-Error "Intake POST failed: $_"
}

Start-Sleep -Seconds 1

Write-Host "Fetching tasks..."
try {
    $tasks = Invoke-RestMethod -Uri "$base/tasks" -Method Get
    Write-Host "Tasks:`n" ($tasks | ConvertTo-Json -Depth 5)
} catch {
    Write-Error "GET /tasks failed: $_"
}

Write-Host "Fetching hobbies (AI-extracted)..."
try {
    $h = Invoke-RestMethod -Uri "$base/hobbies" -Method Get
    Write-Host "Hobbies:`n" ($h | ConvertTo-Json -Depth 5)
} catch {
    Write-Error "GET /hobbies failed: $_"
}

Write-Host "Fetching quote..."
try {
    $q = Invoke-RestMethod -Uri "$base/quote" -Method Get
    Write-Host "Quote:`n" ($q | ConvertTo-Json -Depth 5)
} catch {
    Write-Error "GET /quote failed: $_"
}

Write-Host "Smoke test finished."
