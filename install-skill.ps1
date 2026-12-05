# Install / Sync event-design-agent skill to OpenAI Codex (~/.codex/skills) and/or Antigravity Workspace (.agents/skills)
param(
    [ValidateSet("antigravity", "codex", "all")]
    [string]$Target = "all",
    [string]$WorkspacePath = ""
)

$ErrorActionPreference = "Stop"
$Src = (Resolve-Path -LiteralPath (Split-Path -Parent $MyInvocation.MyCommand.Path)).Path
$Items = @("SKILL.md", "README.md", "CHANGELOG.md", "requirements.txt", "setup.ps1", "bin", "engine", "references", "templates")
$DirItems = @("bin", "engine", "references", "templates")

function Validate-SyncTarget {
    param([Parameter(Mandatory = $true)][string]$Dest)

    $destFull = [System.IO.Path]::GetFullPath($Dest)
    if ($destFull.TrimEnd('\') -ieq $Src.TrimEnd('\')) {
        throw "Đích đồng bộ trùng với thư mục repo nguồn: $destFull"
    }

    $root = [System.IO.Path]::GetPathRoot($destFull)
    if ([string]::IsNullOrWhiteSpace($root) -or -not (Test-Path -LiteralPath $root)) {
        throw "Ổ đĩa hoặc gốc đường dẫn không tồn tại: $destFull"
    }

    # Kiểm tra cả đường dẫn đích lẫn toàn bộ thư mục cha (VD: .agents, .agents\skills, .codex\skills)
    $cur = $destFull.TrimEnd('\')
    while (-not [string]::IsNullOrWhiteSpace($cur)) {
        if (Test-Path -LiteralPath $cur -PathType Leaf) {
            throw "Không thể đồng bộ vì đường dẫn hoặc thư mục cha là một tệp: $cur"
        }
        $parent = [System.IO.Path]::GetDirectoryName($cur)
        if ([string]::IsNullOrWhiteSpace($parent) -or $parent -ieq $cur) {
            break
        }
        $cur = $parent
    }
    return $destFull
}

function Resolve-AntigravityTarget {
    param([string]$ExplicitWorkspace)

    if (-not [string]::IsNullOrWhiteSpace($ExplicitWorkspace)) {
        if (-not (Test-Path -LiteralPath $ExplicitWorkspace -PathType Container)) {
            throw "WorkspacePath không tồn tại hoặc không phải thư mục: $ExplicitWorkspace"
        }
        $resolvedWs = (Resolve-Path -LiteralPath $ExplicitWorkspace).Path
        $leaf = Split-Path -Leaf $resolvedWs
        if ($leaf -ieq ".agents") {
            return (Join-Path $resolvedWs "skills\event-design-agent")
        }
        return (Join-Path $resolvedWs ".agents\skills\event-design-agent")
    }

    $parentDir = Split-Path -Parent $Src
    $agentsDir = Join-Path $parentDir ".agents"
    if (-not (Test-Path -LiteralPath $agentsDir -PathType Container)) {
        throw "Không tìm thấy thư mục .agents tại $parentDir. Truyền rõ -WorkspacePath `"<đường-dẫn-workspace>`" để đồng bộ cho Antigravity."
    }
    return (Join-Path $agentsDir "skills\event-design-agent")
}

function Copy-SkillPayload {
    param([Parameter(Mandatory = $true)][string]$DestFull)

    # Tạo thư mục đích bằng .NET để an toàn với ký tự [ ] và KHÔNG xóa thư mục gốc nhằm giữ nguyên .venv
    [System.IO.Directory]::CreateDirectory($DestFull) | Out-Null

    foreach ($it in $Items) {
        $srcPath = Join-Path $Src $it
        $dstPath = Join-Path $DestFull $it
        if (Test-Path -LiteralPath $dstPath) {
            Remove-Item -LiteralPath $dstPath -Recurse -Force
        }
        if (Test-Path -LiteralPath $srcPath) {
            Copy-Item -LiteralPath $srcPath -Destination $dstPath -Recurse -Force
        }
    }

    # Chỉ dọn __pycache__ bên trong các thư mục payload, tuyệt đối không quét vào .venv
    foreach ($dirIt in $DirItems) {
        $subDir = Join-Path $DestFull $dirIt
        if (Test-Path -LiteralPath $subDir -PathType Container) {
            Get-ChildItem -LiteralPath $subDir -Recurse -Directory -Filter "__pycache__" -ErrorAction SilentlyContinue |
                ForEach-Object { Remove-Item -LiteralPath $_.FullName -Recurse -Force -ErrorAction SilentlyContinue }
        }
    }

    if (-not (Test-Path -LiteralPath (Join-Path $DestFull "SKILL.md") -PathType Leaf)) {
        throw "Đồng bộ không hoàn chỉnh: thiếu SKILL.md tại $DestFull"
    }
}

# Bước 1: Xác thực toàn bộ đích đồng bộ TRƯỚC khi sao chép bất kỳ tệp nào (tránh cập nhật dở dang với -Target all)
$PlannedTargets = @()
if ($Target -eq "codex" -or $Target -eq "all") {
    $CodexSkill = Join-Path $env:USERPROFILE ".codex\skills\event-design-agent"
    $PlannedTargets += @{
        Label = "Codex"
        Dest  = (Validate-SyncTarget -Dest $CodexSkill)
    }
}
if ($Target -eq "antigravity" -or $Target -eq "all") {
    $AgentsSkill = Resolve-AntigravityTarget -ExplicitWorkspace $WorkspacePath
    $PlannedTargets += @{
        Label = "Antigravity Workspace"
        Dest  = (Validate-SyncTarget -Dest $AgentsSkill)
    }
}

# Bước 2: Chỉ thực thi sao chép khi tất cả đích đều hợp lệ
foreach ($entry in $PlannedTargets) {
    Copy-SkillPayload -DestFull $entry.Dest
    Write-Host "[OK] Synced $($entry.Label) skill (preserved .venv if present): $($entry.Dest)"
}
