# Start ClassroomAgent FastAPI backend and React Vite frontend (Windows PowerShell)
$ErrorActionPreference = "Stop"

Write-Host "Initializing SQLite database..." -ForegroundColor Cyan
python backend/init_db.py

Write-Host "Starting FastAPI backend on http://127.0.0.1:8000 ..." -ForegroundColor Green
$backend = Start-Process -FilePath "python" -ArgumentList "-m", "uvicorn", "backend.api.app:app", "--reload", "--port", "8000" -PassThru

Write-Host "Starting React frontend on http://localhost:5173 ..." -ForegroundColor Green
try {
    Set-Location frontend
    npm run dev
}
finally {
    if ($backend -and !$backend.HasExited) {
        Stop-Process -Id $backend.Id -Force
    }
}
