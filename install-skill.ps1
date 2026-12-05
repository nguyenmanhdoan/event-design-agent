# Install / Sync event-design-agent skill to OpenAI Codex (~/.codex/skills) and/or Antigravity Workspace (.agents/skills)
param(
    [ValidateSet("antigravity", "codex", "all")]
    [string]$Target = "all"
)

$ErrorActionPreference = "Stop"
$Src = Split-Path -Parent $MyInvocation.MyCommand.Path
$Items = @("SKILL.md", "README.md", "CHANGELOG.md", "requirements.txt", "setup.ps1", "bin", "engine", "references", "templates")

function Copy-SkillPayload($Dest) {
    if (Test-Path $Dest) { Remove-Item -Recurse -Force $Dest }
    New-Item -ItemType Directory -Force -Path $Dest | Out-Null
    foreach ($it in $Items) {
        $p = Join-Path $Src $it
        if (Test-Path $p) {
            Copy-Item -Path $p -Destination (Join-Path $Dest $it) -Recurse -Force
        }
    }
    Get-ChildItem -Path $Dest -Recurse -Directory -Filter "__pycache__" | Remove-Item -Recurse -Force -ErrorAction SilentlyContinue
}

# 1. OpenAI Codex (~/.codex/skills/event-design-agent)
if ($Target -eq "codex" -or $Target -eq "all") {
    $CodexSkill = Join-Path $env:USERPROFILE ".codex\skills\event-design-agent"
    Copy-SkillPayload $CodexSkill
    Write-Host "[OK] Installed for Codex: $CodexSkill"
}

# 2. Antigravity Workspace (.agents/skills/event-design-agent)
if ($Target -eq "antigravity" -or $Target -eq "all") {
    $RepoRoot = Split-Path -Parent $Src
    $AgentsSkill = Join-Path $RepoRoot ".agents\skills\event-design-agent"
    if (Test-Path (Join-Path $RepoRoot ".agents")) {
        Copy-SkillPayload $AgentsSkill
        Write-Host "[OK] Synced to Antigravity Workspace: $AgentsSkill"
    } else {
        Write-Warning "Không tìm thấy thư mục .agents tại $RepoRoot để đồng bộ Antigravity."
    }
}
