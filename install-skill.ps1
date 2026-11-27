# Install / Sync event-design-agent skill to Codex (~/.codex/skills) and Workspace (.agents/skills)
$ErrorActionPreference = "Stop"
$Src = Split-Path -Parent $MyInvocation.MyCommand.Path
$Items = @("SKILL.md", "README.md", "requirements.txt", "setup.ps1", "bin", "engine", "references", "templates")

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

# 1. Install globally for OpenAI Codex
$CodexSkill = Join-Path $env:USERPROFILE ".codex\skills\event-design-agent"
Copy-SkillPayload $CodexSkill
Write-Host "[OK] Installed for Codex: $CodexSkill"

# 2. Sync into workspace .agents/skills/event-design-agent (Antigravity + Repo Codex)
$RepoRoot = Split-Path -Parent $Src
$AgentsSkill = Join-Path $RepoRoot ".agents\skills\event-design-agent"
if (Test-Path (Join-Path $RepoRoot ".agents")) {
    Copy-SkillPayload $AgentsSkill
    Write-Host "[OK] Synced to Workspace Agents: $AgentsSkill"
}
