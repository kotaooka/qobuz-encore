param(
    [string]$Repo = "",
    [switch]$DryRun
)

$ErrorActionPreference = "Stop"
[Console]::OutputEncoding = [System.Text.Encoding]::UTF8

$script:Title = "Qobuz のユーザー ID とトークンを GitHub に登録する"
$script:Total = 5
$script:Index = 0
$script:Summary = [System.Collections.Generic.List[string]]::new()

function Stage([string]$Name) {
    $script:Index++
    if (-not $DryRun) { Clear-Host }
    Write-Host ""
    Write-Host "$script:Title" -ForegroundColor DarkGray
    Write-Host "[$script:Index / $script:Total] $Name" -ForegroundColor Cyan
    Write-Host ""
}

function Say([string]$Text) { Write-Host $Text }

function Step([string]$Text) { Write-Host "  - $Text" -ForegroundColor Yellow }

function Done([string]$Text) {
    Write-Host "  OK: $Text" -ForegroundColor Green
    $script:Summary.Add($Text)
}

function Fail([string]$Text) {
    Write-Host ""
    Write-Host "  中止: $Text" -ForegroundColor Red
    exit 1
}

function Open-Url([string]$Url) {
    Step "ブラウザで開きます: $Url"
    if ($DryRun) { return }
    if ($IsWindows -or $env:OS -eq "Windows_NT") { Start-Process $Url }
    elseif ($IsMacOS) { & open $Url }
    else { & xdg-open $Url 2>$null }
}

function Ask([string]$Prompt, [string]$Default = "") {
    $suffix = if ($Default) { " [$Default]" } else { "" }
    $value = Read-Host "  $Prompt$suffix"
    if ([string]::IsNullOrWhiteSpace($value)) { $value = $Default }
    return $value.Trim()
}

function Ask-Secret([string]$Prompt) {
    while ($true) {
        $first = Read-Host "  $Prompt" -AsSecureString
        $second = Read-Host "  もう一度入力" -AsSecureString
        $a = [System.Net.NetworkCredential]::new("", $first).Password
        $b = [System.Net.NetworkCredential]::new("", $second).Password
        if ($a -and $a -eq $b) { return $a }
        Write-Host "  一致しないか空です。入力し直してください。" -ForegroundColor Red
    }
}

function Confirm-Step([string]$Prompt) {
    $answer = Read-Host "  $Prompt (y/N)"
    return $answer -match "^[yY]"
}

function Pause-Step { [void](Read-Host "  Enter で次へ") }

function Run([string]$Display, [scriptblock]$Action) {
    if ($DryRun) {
        Write-Host "  [dry-run] $Display" -ForegroundColor DarkGray
        return
    }
    $global:LASTEXITCODE = 0
    & $Action
    if ($LASTEXITCODE -and $LASTEXITCODE -ne 0) { Fail "$Display が失敗しました (exit $LASTEXITCODE)" }
}

function Invoke-Stages {
    Stage "必要な道具を確かめる"
    if (-not (Get-Command gh -ErrorAction SilentlyContinue)) {
        Fail "gh が見つかりません。PowerShell で winget install GitHub.cli を実行してから、もう一度実行してください。"
    }
    Done "gh があります"

    Stage "GitHub にログインしているか確かめる"
    if (-not $DryRun) {
        & gh auth status *> $null
        if ($LASTEXITCODE -ne 0) {
            Say "ブラウザでログインします。画面の案内に従ってください。"
            & gh auth login --web
            if ($LASTEXITCODE -ne 0) { Fail "ログインできませんでした" }
        }
    }
    Done "GitHub にログイン済み"

    Stage "登録先のリポジトリ"
    Say "  qobuz-playlist-maker を fork した、あなたのリポジトリを指定します。"
    $script:Repo = Ask "リポジトリ（owner/name）" $Repo
    if ($script:Repo -notmatch "^[^/\s]+/[^/\s]+$") { Fail "owner/name の形で入力してください: $script:Repo" }
    if (-not $DryRun) {
        & gh repo view $script:Repo --json name *> $null
        if ($LASTEXITCODE -ne 0) { Fail "リポジトリが見つかりません: $script:Repo" }
    }
    Done "リポジトリ: $script:Repo"

    Stage "Qobuz のユーザー ID とトークンを取り出す"
    Open-Url "https://play.qobuz.com"
    Say "  1. 開いたページで Qobuz にログインする"
    Say "  2. F12 キーで開発者ツールを開く"
    Say "  3. 「Application」タブ → 左の「Local Storage」 → https://play.qobuz.com を選ぶ"
    Say "  4. キーが localuser の行の値から、""id"" の数字と ""token"" の文字列を探す"
    Say ""
    $script:UserId = Ask "ユーザー ID（""id"" の数字）"
    if ($script:UserId -notmatch "^\d+$") { Fail "ユーザー ID は数字です: $script:UserId" }
    Say "  トークンは画面に表示されません。"
    $script:Token = Ask-Secret "トークン（""token"" の文字列）"
    $script:Token = $script:Token.Trim().Trim('"')
    Done "ユーザー ID とトークンを受け取りました"

    Stage "GitHub の Secrets に登録する"
    Step "Secrets: QOBUZ_USER_ID / QOBUZ_AUTH_TOKEN を $script:Repo に登録します（同じ名前があれば上書き）"
    if (-not (Confirm-Step "登録しますか")) { Fail "登録を取りやめました" }
    try {
        Run "gh secret set QOBUZ_USER_ID" { & gh secret set QOBUZ_USER_ID --repo $script:Repo --body $script:UserId }
        Run "gh secret set QOBUZ_AUTH_TOKEN" { & gh secret set QOBUZ_AUTH_TOKEN --repo $script:Repo --body $script:Token }
    }
    finally {
        $script:Token = $null
    }
    Run "gh secret list" { & gh secret list --repo $script:Repo }
    Done "Secrets を登録しました"
}

Invoke-Stages
Write-Host ""
Write-Host "完了しました。" -ForegroundColor Green
foreach ($line in $script:Summary) { Write-Host "  - $line" }
Write-Host ""
Write-Host "次に、GitHub の Actions タブで「chart」を開き、「Run workflow」で一度実行してください。"
