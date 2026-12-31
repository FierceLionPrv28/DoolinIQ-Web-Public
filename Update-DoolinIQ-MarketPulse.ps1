$ErrorActionPreference = 'Stop'
Set-Location 'C:\Users\dorea\OneDrive\DoolinIQ-Web-Public'
$src = 'C:\Users\dorea\OneDrive\Singularity\01 Executive Workbook\Executive Trade Workbook v2.0.xlsm'
$pulse = 'C:\Users\dorea\OneDrive\DoolinIQ-Web-Public\PublicData\DoolinIQ_Market_Pulse.json'
$wanted = @('SOUN','F','NG','ESRT','EVCM','PLAY','FLO','BLDP','BB','LUMN','TSLA','SNAP','AMC','SPCX','AMZN','COTY','COUR','CXM','LZ','SMR','UPS','WOOF','ZIP','DJT','BCNWF')
$excel = $null
$started = $false
try { $excel = [Runtime.InteropServices.Marshal]::GetActiveObject('Excel.Application') }
catch {
  $excel = New-Object -ComObject Excel.Application
  $started = $true
  $excel.Visible = $false
  $excel.DisplayAlerts = $false
}
$wb = $null
foreach ($book in @($excel.Workbooks)) {
  if ([string]$book.Name -eq 'Executive Trade Workbook v2.0.xlsm') { $wb = $book }
}
$opened = $false
if (-not $wb) {
  if (-not (Test-Path -LiteralPath $src)) { throw 'The Executive Trade Workbook file was not found. Nothing was changed.' }
  $wb = $excel.Workbooks.Open($src, 0, $true)
  $opened = $true
}
if (-not $wb) { throw 'Excel did not open the workbook. Nothing was changed.' }
$seen = @{}
try {
  $ws = $wb.Worksheets.Item('Theme Watchlist')
  $used = $ws.UsedRange
  $values = $used.Value2
  $firstRow = [int]$used.Row
  $firstCol = [int]$used.Column
  $rowsCount = [int]$used.Rows.Count
  $colsCount = [int]$used.Columns.Count
  for ($i = 1; $i -le $rowsCount; $i++) {
    $sheetRow = $firstRow + $i - 1
    $colIndex = 1 - $firstCol + 1
    if ($rowsCount -eq 1 -and $colsCount -eq 1) { $raw = $values }
    elseif ($rowsCount -eq 1 -or $colsCount -eq 1) { $raw = $values[$i] }
    else { $raw = $values[$i, $colIndex] }
    $ticker = ([string]$raw).Trim().ToUpper()
    if ($wanted -notcontains $ticker) { continue }
    $change = $null
    for ($attempt = 1; $attempt -le 8; $attempt++) {
      try {
        $change = $ws.Evaluate('IFERROR(FIELDVALUE(B' + $sheetRow + ',"Change (%)"),"")')
        break
      } catch { Start-Sleep -Milliseconds 500 }
    }
    if ($change -is [System.Array]) { $change = $change[0] }
    if ($change -isnot [double] -and $change -isnot [int] -and $change -isnot [decimal]) { continue }
    $seen[$ticker] = [math]::Round(([double]$change) * 100, 4)
  }
} finally {
  if ($opened -and $wb) { try { $wb.Close($false) } catch {} }
  if ($started -and $excel) { try { $excel.Quit() } catch {} }
}
$missing = @($wanted | Where-Object { -not $seen.ContainsKey($_) })
if ($missing.Count -gt 0) { throw ('Missing workbook day change for: ' + ($missing -join ', ') + '. Nothing was changed.') }
$observed = (Get-Date).ToUniversalTime()
$rows = @()
foreach ($ticker in ($wanted | Sort-Object)) {
  $rows += [ordered]@{
    ticker = $ticker
    changePercent = $seen[$ticker]
    source = 'Executive Trade Workbook v2.0 Theme Watchlist'
    observedAtUtc = $observed.ToString('yyyy-MM-ddTHH:mm:ssZ')
    expiresAtUtc = $observed.AddHours(24).ToString('yyyy-MM-ddTHH:mm:ssZ')
  }
}
$payload = [ordered]@{
  updateMethod = 'workbook'
  schemaVersion = '1.0'
  observations = $rows
}
$utf8 = New-Object System.Text.UTF8Encoding $false
[System.IO.File]::WriteAllText($pulse, ($payload | ConvertTo-Json -Depth 5), $utf8)
$branch = (git branch --show-current).Trim()
if ($branch -ne 'main') { throw 'The public folder is not on main. The pulse file was written, but nothing was committed.' }
git add -- 'PublicData/DoolinIQ_Market_Pulse.json'
$staged = @(git diff --cached --name-only)
if ($staged.Count -eq 0) { exit 0 }
if ($staged.Count -ne 1 -or $staged[0] -ne 'PublicData/DoolinIQ_Market_Pulse.json') {
  git restore --staged -- 'PublicData/DoolinIQ_Market_Pulse.json'
  throw 'Staged files were not only the pulse file. Nothing was committed.'
}
git commit -m "Refresh market pulse from Theme Watchlist"
if ($LASTEXITCODE -ne 0) { throw 'Commit failed. Nothing was pushed.' }
$env:GIT_TERMINAL_PROMPT = '0'
git push origin main
if ($LASTEXITCODE -ne 0) { throw 'Push failed.' }