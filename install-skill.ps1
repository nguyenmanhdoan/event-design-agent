# Install / Sync event-design-agent skill to OpenAI Codex (~/.codex/skills) and/or Antigravity Workspace (.agents/skills)
param(
    [ValidateSet("antigravity", "codex", "all")]
    [string]$Target = "all",
    [string]$WorkspacePath = ""
)

$ErrorActionPreference = "Stop"
$Src = (Resolve-Path (Split-Path -Parent $MyInvocation.MyCommand.Path)).Path
$Items = @("SKILL.md", "README.md", "CHANGELOG.md", "requirements.txt", "setup.ps1", "bin", "engine", "references", "templates")
$DirItems = @("bin", "engine", "references", "templates")

function Copy-SkillPayload {
    param([Parameter(Mandatory = $true)][string]$Dest)

    $destFull = [System.IO.Path]::GetFullPath($Dest)
    if ($destFull.TrimEnd('\') -ieq $Src.TrimEnd('\')) {
        throw "Đích đồng bộ trùng với thư mục repo nguồn: $destFull"
    }

    # Tạo thư mục đích nếu chưa có; KHÔNG xóa thư mục gốc để giữ nguyên .venv và dữ liệu cục bộ
    New-Item -ItemType Directory -Force -Path $destFull | Out-Null

    foreach ($it in $Items) {
        $srcPath = Join-Path $Src $it
        $dstPath = Join-Path $destFull $it
        if (Test-Path $dstPath) {
            Remove-Item -Path $dstPath -Recurse -Force
        }
        if (Test-Path $srcPath) {
            Copy-Item -Path $srcPath -Destination $dstPath -Recurse -Force
        }
    }

    # Chỉ dọn __pycache__ bên trong các thư mục payload, tuyệt đối không quét vào .venv
    foreach ($dirIt in $DirItems) {
        $subDir = Join-Path $destFull $dirIt
        if (Test-Path $subDir) {
            Get-ChildItem -Path $subDir -Recurse -Directory -Filter "__pycache__" -ErrorAction SilentlyContinue |
                Remove-Item -Recurse -Force -ErrorAction SilentlyContinue
        }
    }

    if (-not (Test-Path (Join-Path $destFull "SKILL.md"))) {
        throw "Đồng bộ không hoàn chỉnh: thiếu SKILL.md tại $destFull"
    }
}

function Resolve-AntigravityTarget {
    param([string]$ExplicitWorkspace)

    if (-not [string]::IsNullOrWhiteSpace($ExplicitWorkspace)) {
        if (-not (Test-Path -Path $ExplicitWorkspace -PathType Container)) {
            throw "WorkspacePath không tồn tại hoặc không phải thư mục: $ExplicitWorkspace"
        }
        $resolvedWs = (Resolve-Path $ExplicitWorkspace).Path
        $leaf = Split-Path -Leaf $resolvedWs
        if ($leaf -ieq ".agents") {
            return (Join-Path $resolvedWs "skills\event-design-agent")
        }
        return (Join-Path $resolvedWs ".agents\skills\event-design-agent")
    }

    $parentDir = Split-Path -Parent $Src
    $agentsDir = Join-Path $parentDir ".agents"
    if (-not (Test-Path -Path $agentsDir -PathType Container)) {
        throw "Không tìm thấy thư mục .agents tại $parentDir. Truyền rõ -WorkspacePath `"<đường-dẫn-workspace>`" để đồng bộ cho Antigravity."
    }
    return (Join-Path $agentsDir "skills\event-design-agent")
}

# 1. OpenAI Codex (~/.codex/skills/event-design-agent)
if ($Target -eq "codex" -or $Target -eq "all") {
    $CodexSkill = Join-Path $env:USERPROFILE ".codex\skills\event-design-agent"
    Copy-SkillPayload -Dest $CodexSkill
    Write-Host "[OK] Updated Codex skill (preserved .venv if present): $CodexSkill"
}

# 2. Antigravity Workspace (<workspace>/.agents/skills/event-design-agent)
if ($Target -eq "antigravity" -or $Target -eq "all") {
    $AgentsSkill = Resolve-AntigravityTarget -ExplicitWorkspace $WorkspacePath
    Copy-SkillPayload -Dest $AgentsSkill
    Write-Host "[OK] Synced Antigravity Workspace skill (preserved .venv if present): $AgentsSkill"
}
