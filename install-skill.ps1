# Install / Sync event-design-agent skill to OpenAI Codex (~/.codex/skills) and/or Antigravity Workspace (.agents/skills)
param(
    [ValidateSet("antigravity", "codex", "all")]
    [string]$Target = "all",
    [string]$WorkspacePath = ""
)

$ErrorActionPreference = "Stop"

# Win32 helper: phân giải đường dẫn vật lý thật qua junction, symlink và ổ đĩa subst trên Windows PowerShell 5.1
if (-not ("EdaPhysicalPathHelper" -as [type])) {
    Add-Type -TypeDefinition @"
using System;
using System.IO;
using System.Runtime.InteropServices;
using System.Text;

public static class EdaPhysicalPathHelper {
    private const uint FILE_SHARE_READ = 0x00000001;
    private const uint FILE_SHARE_WRITE = 0x00000002;
    private const uint FILE_SHARE_DELETE = 0x00000004;
    private const uint OPEN_EXISTING = 3;
    private const uint FILE_FLAG_BACKUP_SEMANTICS = 0x02000000;
    private static readonly IntPtr INVALID_HANDLE_VALUE = new IntPtr(-1);

    [DllImport("kernel32.dll", CharSet = CharSet.Unicode, SetLastError = true)]
    private static extern IntPtr CreateFileW(
        string lpFileName,
        uint dwDesiredAccess,
        uint dwShareMode,
        IntPtr lpSecurityAttributes,
        uint dwCreationDisposition,
        uint dwFlagsAndAttributes,
        IntPtr hTemplateFile
    );

    [DllImport("kernel32.dll", CharSet = CharSet.Unicode, SetLastError = true)]
    private static extern uint GetFinalPathNameByHandleW(
        IntPtr hFile,
        StringBuilder lpszFilePath,
        uint cchFilePath,
        uint dwFlags
    );

    [DllImport("kernel32.dll", SetLastError = true)]
    private static extern bool CloseHandle(IntPtr hObject);

    public static string GetFinalPath(string path) {
        IntPtr h = CreateFileW(
            path,
            0,
            FILE_SHARE_READ | FILE_SHARE_WRITE | FILE_SHARE_DELETE,
            IntPtr.Zero,
            OPEN_EXISTING,
            FILE_FLAG_BACKUP_SEMANTICS,
            IntPtr.Zero
        );
        if (h == INVALID_HANDLE_VALUE) {
            int err = Marshal.GetLastWin32Error();
            throw new IOException("Không thể phân giải đường dẫn vật lý cho: " + path + " (Win32 error " + err + ")");
        }
        try {
            StringBuilder sb = new StringBuilder(1024);
            uint res = GetFinalPathNameByHandleW(h, sb, (uint)sb.Capacity, 0);
            if (res == 0) {
                int err = Marshal.GetLastWin32Error();
                throw new IOException("GetFinalPathNameByHandleW thất bại cho: " + path + " (Win32 error " + err + ")");
            }
            if (res >= sb.Capacity) {
                sb = new StringBuilder((int)res + 1);
                res = GetFinalPathNameByHandleW(h, sb, (uint)sb.Capacity, 0);
                if (res == 0) {
                    int err = Marshal.GetLastWin32Error();
                    throw new IOException("GetFinalPathNameByHandleW thất bại cho: " + path + " (Win32 error " + err + ")");
                }
            }
            string raw = sb.ToString();
            if (raw.StartsWith(@"\\?\UNC\", StringComparison.OrdinalIgnoreCase)) {
                return @"\\" + raw.Substring(8);
            }
            if (raw.StartsWith(@"\\?\", StringComparison.OrdinalIgnoreCase)) {
                return raw.Substring(4);
            }
            return raw;
        } finally {
            CloseHandle(h);
        }
    }
}
"@
}

function Get-PhysicalPath {
    param([Parameter(Mandatory = $true)][string]$PathText)

    $full = [System.IO.Path]::GetFullPath($PathText)
    $cur = $full.TrimEnd('\')
    if ($cur -match '^[A-Za-z]:$') { $cur = "$cur\" }
    $tail = New-Object System.Collections.Generic.List[string]

    while (-not (Test-Path -LiteralPath $cur)) {
        $leaf = [System.IO.Path]::GetFileName($cur)
        $parent = [System.IO.Path]::GetDirectoryName($cur)
        if ([string]::IsNullOrWhiteSpace($parent) -or $parent -ieq $cur) {
            throw "Không tìm thấy thư mục gốc hợp lệ cho đường dẫn: $full"
        }
        $tail.Insert(0, $leaf)
        $cur = $parent
    }

    $physBase = ([EdaPhysicalPathHelper]::GetFinalPath($cur)).TrimEnd('\')
    foreach ($seg in $tail) {
        $physBase = Join-Path $physBase $seg
    }
    return $physBase.TrimEnd('\')
}

function Test-PhysicalOverlap {
    param(
        [Parameter(Mandatory = $true)][string]$PathA,
        [Parameter(Mandatory = $true)][string]$PathB
    )
    $a = $PathA.TrimEnd('\')
    $b = $PathB.TrimEnd('\')
    if ($a -ieq $b) { return $true }
    if ($a.StartsWith("$b\", [System.StringComparison]::OrdinalIgnoreCase)) { return $true }
    if ($b.StartsWith("$a\", [System.StringComparison]::OrdinalIgnoreCase)) { return $true }
    return $false
}

$Src = (Resolve-Path -LiteralPath (Split-Path -Parent $MyInvocation.MyCommand.Path)).Path
$SrcPhysical = Get-PhysicalPath -PathText $Src
$Items = @("SKILL.md", "README.md", "CHANGELOG.md", "requirements.txt", "setup.ps1", "bin", "engine", "references", "templates")
$DirItems = @("bin", "engine", "references", "templates")
$RequiredDirs = @("bin", "engine", "references", "templates")
$RequiredFiles = @(
    "SKILL.md",
    "requirements.txt",
    "setup.ps1",
    "bin\eda.cmd",
    "bin\eda",
    "engine\eda.py",
    "engine\kv_engine.py",
    "engine\untra_deck.py",
    "engine\composer.py",
    "engine\content_lock.py",
    "engine\mockup3d.py",
    "engine\pipeline_bridge.py",
    "engine\prepress.py",
    "engine\presets.py",
    "engine\qa.py",
    "engine\ref_inspector.py",
    "engine\reuse.py",
    "engine\vdp.py",
    "engine\brand_kit.py",
    "references\event-schema.md",
    "references\prompt-architecture-and-canva.md",
    "references\storytelling-proposal-playbook.md"
)

function Assert-PayloadComplete {
    param(
        [Parameter(Mandatory = $true)][string]$RootDir,
        [Parameter(Mandatory = $true)][string]$Context
    )
    $missing = @()
    foreach ($d in $RequiredDirs) {
        if (-not (Test-Path -LiteralPath (Join-Path $RootDir $d) -PathType Container)) {
            $missing += "$d/"
        }
    }
    foreach ($f in $RequiredFiles) {
        if (-not (Test-Path -LiteralPath (Join-Path $RootDir $f) -PathType Leaf)) {
            $missing += $f
        }
    }
    if ($missing.Count -gt 0) {
        throw "Bộ skill không đầy đủ tại $Context ($RootDir); thiếu các thành phần bắt buộc: $($missing -join ', ')"
    }
}

function Validate-SyncTarget {
    param([Parameter(Mandatory = $true)][string]$Dest)

    $destFull = [System.IO.Path]::GetFullPath($Dest)
    $root = [System.IO.Path]::GetPathRoot($destFull)
    if ([string]::IsNullOrWhiteSpace($root) -or -not (Test-Path -LiteralPath $root)) {
        throw "Ổ đĩa hoặc gốc đường dẫn không tồn tại: $destFull"
    }

    # Kiểm tra cả đường dẫn đích lẫn toàn bộ thư mục cha không phải tệp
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

    # Phân giải đường dẫn vật lý thật qua junction/symlink và chặn trùng/lồng với repo nguồn
    $destPhysical = Get-PhysicalPath -PathText $destFull
    if (Test-PhysicalOverlap -PathA $destPhysical -PathB $SrcPhysical) {
        throw "Đích đồng bộ trỏ về hoặc lồng với thư mục repo nguồn (`$destFull` -> `$destPhysical`, nguồn: `$SrcPhysical`). Từ chối thao tác để bảo vệ repo."
    }

    return @{
        Logical  = $destFull
        Physical = $destPhysical
    }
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

function Stage-SkillPayload {
    param(
        [Parameter(Mandatory = $true)][string]$DestLogical,
        [Parameter(Mandatory = $true)][string]$RunId
    )

    $parentDir = [System.IO.Path]::GetDirectoryName($DestLogical.TrimEnd('\'))
    $parentExisted = Test-Path -LiteralPath $parentDir -PathType Container
    if (-not $parentExisted) {
        [System.IO.Directory]::CreateDirectory($parentDir) | Out-Null
    }

    $stageDir = Join-Path $parentDir ".eda-stage-$RunId"
    [System.IO.Directory]::CreateDirectory($stageDir) | Out-Null

    foreach ($it in $Items) {
        $srcPath = Join-Path $Src $it
        $stageItem = Join-Path $stageDir $it
        if (Test-Path -LiteralPath $srcPath) {
            Copy-Item -LiteralPath $srcPath -Destination $stageItem -Recurse -Force
        }
    }

    foreach ($dirIt in $DirItems) {
        $subDir = Join-Path $stageDir $dirIt
        if (Test-Path -LiteralPath $subDir -PathType Container) {
            Get-ChildItem -LiteralPath $subDir -Recurse -Directory -Filter "__pycache__" -ErrorAction SilentlyContinue |
                ForEach-Object { Remove-Item -LiteralPath $_.FullName -Recurse -Force -ErrorAction SilentlyContinue }
        }
    }

    Assert-PayloadComplete -RootDir $stageDir -Context "bản staging"

    return @{
        StageDir      = $stageDir
        ParentDir     = $parentDir
        ParentExisted = $parentExisted
    }
}

function Rollback-Target {
    param([Parameter(Mandatory = $true)][hashtable]$Tx)

    $destFull = $Tx.DestLogical
    $backupDir = $Tx.BackupDir
    $errors = @()

    foreach ($it in $Items) {
        $dstPath = Join-Path $destFull $it
        $bakPath = Join-Path $backupDir $it
        $wasTouched = ($Tx.TouchedItems -contains $it)
        if (-not $wasTouched) {
            continue
        }
        try {
            if (Test-Path -LiteralPath $bakPath) {
                if (Test-Path -LiteralPath $dstPath) {
                    Remove-Item -LiteralPath $dstPath -Recurse -Force
                }
                Copy-Item -LiteralPath $bakPath -Destination $dstPath -Recurse -Force
            } else {
                if (Test-Path -LiteralPath $dstPath) {
                    Remove-Item -LiteralPath $dstPath -Recurse -Force
                }
            }
        } catch {
            $errors += "$it ($($_.Exception.Message))"
        }
    }

    if (-not $Tx.DestExistedBefore -and (Test-Path -LiteralPath $destFull -PathType Container)) {
        $remaining = @(Get-ChildItem -LiteralPath $destFull -Force -ErrorAction SilentlyContinue)
        if ($remaining.Count -eq 0) {
            Remove-Item -LiteralPath $destFull -Force -ErrorAction SilentlyContinue
        }
    }

    if ($errors.Count -eq 0) {
        Write-Warning "[ROLLBACK OK] Đã khôi phục $($Tx.Label) về trạng thái trước cập nhật (giữ nguyên .venv): $destFull"
        return $true
    }
    Write-Warning "[ROLLBACK FAILED] Khôi phục $($Tx.Label) gặp lỗi ở: $($errors -join '; '). Giữ nguyên bản sao lưu tại: $backupDir"
    return $false
}

# Bước 0: Xác thực bộ skill nguồn có đủ toàn bộ thành phần bắt buộc trước khi chạm vào bất kỳ đích nào
Assert-PayloadComplete -RootDir $Src -Context "repo nguồn"

# Bước 1: Xác thực toàn bộ đích (đường dẫn cha + đích vật lý qua junction/symlink + chống trùng đích) TRƯỚC khi ghi bất kỳ tệp nào
$PlannedTargets = @()
if ($Target -eq "codex" -or $Target -eq "all") {
    $CodexSkill = Join-Path $env:USERPROFILE ".codex\skills\event-design-agent"
    $v = Validate-SyncTarget -Dest $CodexSkill
    $PlannedTargets += @{
        Label    = "Codex"
        Logical  = $v.Logical
        Physical = $v.Physical
    }
}
if ($Target -eq "antigravity" -or $Target -eq "all") {
    $AgentsSkill = Resolve-AntigravityTarget -ExplicitWorkspace $WorkspacePath
    $v = Validate-SyncTarget -Dest $AgentsSkill
    $PlannedTargets += @{
        Label    = "Antigravity Workspace"
        Logical  = $v.Logical
        Physical = $v.Physical
    }
}

for ($i = 0; $i -lt $PlannedTargets.Count; $i++) {
    for ($j = $i + 1; $j -lt $PlannedTargets.Count; $j++) {
        if (Test-PhysicalOverlap -PathA $PlannedTargets[$i].Physical -PathB $PlannedTargets[$j].Physical) {
            throw "Hai đích đồng bộ trỏ về cùng một vị trí vật lý: $($PlannedTargets[$i].Label) ($($PlannedTargets[$i].Physical)) và $($PlannedTargets[$j].Label) ($($PlannedTargets[$j].Physical))."
        }
    }
}

$RunId = [System.Guid]::NewGuid().ToString("N").Substring(0, 10)
$StagedList = @()
$BackupDirs = @()
$RetainedBackups = New-Object System.Collections.Generic.HashSet[string]([System.StringComparer]::OrdinalIgnoreCase)
$TxRecords = @()
$SyncSucceeded = $false

try {
    # Bước 2: Chuẩn bị và kiểm tra đủ tệp ở vùng tạm cạnh mỗi đích trước khi chạm vào bản đang chạy
    foreach ($entry in $PlannedTargets) {
        $st = Stage-SkillPayload -DestLogical $entry.Logical -RunId $RunId
        $StagedList += @{
            Entry         = $entry
            StageDir      = $st.StageDir
            ParentDir     = $st.ParentDir
            ParentExisted = $st.ParentExisted
        }
    }

    # Bước 3: Sao lưu phần do bộ cài quản lý (giữ nguyên .venv) và áp bản mới; tự động hoàn tác cả hai đích nếu có lỗi
    foreach ($st in $StagedList) {
        $entry = $st.Entry
        $destFull = $entry.Logical
        $destExisted = Test-Path -LiteralPath $destFull -PathType Container
        $backupDir = Join-Path $st.ParentDir ".eda-backup-$RunId"
        [System.IO.Directory]::CreateDirectory($backupDir) | Out-Null
        $BackupDirs += $backupDir

        if ($destExisted) {
            foreach ($it in $Items) {
                $dstPath = Join-Path $destFull $it
                if (Test-Path -LiteralPath $dstPath) {
                    Copy-Item -LiteralPath $dstPath -Destination (Join-Path $backupDir $it) -Recurse -Force
                }
            }
        } else {
            [System.IO.Directory]::CreateDirectory($destFull) | Out-Null
        }

        $tx = @{
            Label             = $entry.Label
            DestLogical       = $destFull
            BackupDir         = $backupDir
            DestExistedBefore = $destExisted
            TouchedItems      = @()
        }
        $TxRecords += $tx

        foreach ($it in $Items) {
            $stageItem = Join-Path $st.StageDir $it
            $dstPath = Join-Path $destFull $it
            $hasDst = Test-Path -LiteralPath $dstPath
            $hasStage = Test-Path -LiteralPath $stageItem
            if ($hasDst -or $hasStage) {
                # Ghi nhận mục TRƯỚC khi xóa hoặc bắt đầu sao chép để hoàn tác dọn sạch kể cả tệp chép dở
                $tx.TouchedItems += $it
            }
            if ($hasDst) {
                Remove-Item -LiteralPath $dstPath -Recurse -Force
            }
            if ($hasStage) {
                Copy-Item -LiteralPath $stageItem -Destination $dstPath -Recurse -Force
            }
        }

        Assert-PayloadComplete -RootDir $destFull -Context "đích sau cập nhật ($($entry.Label))"
    }

    $SyncSucceeded = $true
    # Chỉ báo thành công sau khi tất cả đích hoàn tất
    foreach ($tx in $TxRecords) {
        Write-Host "[OK] Synced $($tx.Label) skill (preserved .venv if present): $($tx.DestLogical)"
    }
} catch {
    $origErr = $_
    Write-Warning "[SYNC FAILED] Lỗi trong quá trình đồng bộ: $($origErr.Exception.Message). Bắt đầu hoàn tác..."
    for ($k = $TxRecords.Count - 1; $k -ge 0; $k--) {
        $ok = Rollback-Target -Tx $TxRecords[$k]
        if (-not $ok -and $TxRecords[$k].BackupDir) {
            [void]$RetainedBackups.Add($TxRecords[$k].BackupDir)
        }
    }
    throw $origErr
} finally {
    # Chỉ dọn bản sao lưu khi đồng bộ thành công hoặc đích đó đã khôi phục hoàn toàn không lỗi
    foreach ($bdir in $BackupDirs) {
        if ($bdir -and (Test-Path -LiteralPath $bdir)) {
            if ($SyncSucceeded -or (-not $RetainedBackups.Contains($bdir))) {
                Remove-Item -LiteralPath $bdir -Recurse -Force -ErrorAction SilentlyContinue
            }
        }
    }
    foreach ($st in $StagedList) {
        if ($st.StageDir -and (Test-Path -LiteralPath $st.StageDir)) {
            Remove-Item -LiteralPath $st.StageDir -Recurse -Force -ErrorAction SilentlyContinue
        }
    }
}
