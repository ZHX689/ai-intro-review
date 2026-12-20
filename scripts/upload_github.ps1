$ErrorActionPreference = 'Stop'
$env:GIT_TERMINAL_PROMPT = '0'
$env:GCM_INTERACTIVE = 'Never'
$out = "protocol=https`nhost=github.com`n`n" | git credential fill 2>$null
$pw = ($out | Select-String '^password=').Line -replace '^password=', ''
$headers = @{ Authorization = "Bearer $pw"; 'User-Agent' = 'DSH'; Accept = 'application/vnd.github+json' }
$api = 'https://api.github.com/repos/ZHX689/ai-intro-review'

function Invoke-GH([string]$Method, [string]$Uri, [string]$Body = $null) {
  for ($i = 1; $i -le 8; $i++) {
    try {
      if ($Body) {
        return Invoke-RestMethod -Method $Method -Uri $Uri -Headers $headers -ContentType 'application/json' -Body $Body -TimeoutSec 60
      }
      return Invoke-RestMethod -Method $Method -Uri $Uri -Headers $headers -TimeoutSec 60
    } catch {
      Write-Output "attempt $i failed: $($_.Exception.Message)"
      if ($i -eq 8) { throw }
      Start-Sleep -Seconds 3
    }
  }
}

$ref = Invoke-GH 'GET' "$api/git/refs/heads/main"
$parent = $ref.object.sha
$root = Split-Path -Parent $PSScriptRoot
$items = @()
foreach ($f in Get-ChildItem -LiteralPath $root -Recurse -File -Force | Where-Object { $_.FullName -notmatch '\\\.git\\' }) {
  $rel = $f.FullName.Substring($root.Length + 1).Replace('\', '/')
  $b64 = [Convert]::ToBase64String([IO.File]::ReadAllBytes($f.FullName))
  $bb = @{ content = $b64; encoding = 'base64' } | ConvertTo-Json -Compress
  $blob = Invoke-GH 'POST' "$api/git/blobs" $bb
  $items += [ordered]@{ path = $rel; mode = '100644'; type = 'blob'; sha = $blob.sha }
  Write-Output "blob $rel $($blob.sha.Substring(0, 8))"
}
$tb = @{ tree = $items } | ConvertTo-Json -Depth 12 -Compress
$tree = Invoke-GH 'POST' "$api/git/trees" $tb
$cb = @{ message = 'Create AI introduction practice website with 223 questions'; tree = $tree.sha; parents = @($parent) } | ConvertTo-Json -Depth 6 -Compress
$commit = Invoke-GH 'POST' "$api/git/commits" $cb
$rb = @{ sha = $commit.sha; force = $false } | ConvertTo-Json -Compress
$updated = Invoke-GH 'PATCH' "$api/git/refs/heads/main" $rb
Write-Output "blobs=$($items.Count) parent=$parent commit=$($commit.sha) ref=$($updated.object.sha)"
