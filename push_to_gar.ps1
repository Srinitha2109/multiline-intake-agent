# push_to_gar.ps1
# ─────────────────────────────────────────────────────────────────────────────
# Builds all 4 service images and pushes them to Google Artifact Registry.
# Prerequisites:
#   - Docker Desktop running
#   - gcloud CLI installed and authenticated (gcloud auth login)
#   - Artifact Registry API enabled in your project
# Usage:
#   .\push_to_gar.ps1
# ─────────────────────────────────────────────────────────────────────────────

$ErrorActionPreference = "Stop"

# ── CONFIG — edit these if needed ────────────────────────────────────────────
$PROJECT_ID   = "silver-osprey-494905-j2"
$REGION       = "us-central1"
$REPO         = "intake-agents"          # Artifact Registry repo name
$TAG          = "latest"
# ─────────────────────────────────────────────────────────────────────────────

$REGISTRY = "$REGION-docker.pkg.dev/$PROJECT_ID/$REPO"

Write-Host "`n=== Step 1: Authenticate Docker with GAR ===" -ForegroundColor Cyan
gcloud auth configure-docker "$REGION-docker.pkg.dev" --quiet

Write-Host "`n=== Step 2: Create Artifact Registry repo (if not exists) ===" -ForegroundColor Cyan
gcloud artifacts repositories create $REPO `
    --repository-format=docker `
    --location=$REGION `
    --project=$PROJECT_ID `
    --quiet 2>$null
if ($LASTEXITCODE -ne 0) {
    Write-Host "  (repo already exists — skipping)" -ForegroundColor Yellow
}

# ── Service definitions: [service-name, Dockerfile] ──────────────────────────
$services = @(
    @{ name = "document-parser"; dockerfile = "Dockerfile.document_parser" },
    @{ name = "validator";       dockerfile = "Dockerfile.validator"       },
    @{ name = "router";          dockerfile = "Dockerfile.router"          },
    @{ name = "orchestrator";    dockerfile = "Dockerfile.orchestrator"    }
)

foreach ($svc in $services) {
    $imageName = "$REGISTRY/$($svc.name):$TAG"

    Write-Host "`n=== Building $($svc.name) ===" -ForegroundColor Cyan
    docker build -f $svc.dockerfile -t $imageName .

    Write-Host "=== Pushing $($svc.name) to GAR ===" -ForegroundColor Cyan
    docker push $imageName

    Write-Host "  ✅ $imageName" -ForegroundColor Green
}

Write-Host "`n=== All images pushed to GAR ===" -ForegroundColor Green
Write-Host "Registry: $REGISTRY" -ForegroundColor White

Write-Host "`nDeploy to Cloud Run with:" -ForegroundColor Yellow
foreach ($svc in $services) {
    $imageName = "$REGISTRY/$($svc.name):$TAG"
    Write-Host "  gcloud run deploy $($svc.name) --image $imageName --region $REGION --project $PROJECT_ID --allow-unauthenticated" -ForegroundColor DarkYellow
}
