# Enable GitHub Actions and save the CI/CD secrets and variables in the eight component forks.
# Run in your own PowerShell, where gh is signed in as peng2026-cloud.
# Needs $HOME/final-kubeconfig.b64 (base64 kubeconfig of BestBuyCluster) and a Docker Hub
# access token with read and write access (typed at the prompt, never stored in a file).

$owner = "peng2026-cloud"
$dockerUser = "zhizunbao2019"
$services = "store-front", "store-admin", "order-service", "product-service",
            "makeline-service", "ai-service", "virtual-customer", "virtual-worker"

$login = gh api user --jq .login
if ($login -ne $owner) { throw "gh is signed in as '$login'. Run: gh auth login --hostname github.com --web (choose $owner)" }

$kubeFile = "$HOME/final-kubeconfig.b64"
if (-not (Test-Path -LiteralPath $kubeFile)) { throw "Missing $kubeFile" }
$kube = Get-Content -Raw -LiteralPath $kubeFile

$secure = Read-Host "Docker Hub access token (hidden)" -AsSecureString
$token = [Runtime.InteropServices.Marshal]::PtrToStringBSTR([Runtime.InteropServices.Marshal]::SecureStringToBSTR($secure))

foreach ($s in $services) {
    $repo = "$owner/$s-L8"
    Write-Host "== $repo" -ForegroundColor Cyan
    gh api -X PUT "repos/$repo/actions/permissions" -F enabled=true -f allowed_actions=all
    gh secret set DOCKER_USERNAME --body $dockerUser --repo $repo
    gh secret set DOCKER_PASSWORD --body $token --repo $repo
    gh secret set KUBE_CONFIG_DATA --body $kube --repo $repo
    gh variable set DOCKER_IMAGE_NAME --body "${s}:final" --repo $repo
    gh variable set DEPLOYMENT_NAME --body $s --repo $repo
    gh variable set CONTAINER_NAME --body $s --repo $repo
    gh variable list --repo $repo
}
$token = $null
