[CmdletBinding()]
param(
    [Parameter(Mandatory)][string]$TemplatePath,
    [Parameter(Mandatory)][string]$FillPlanPath,
    [Parameter(Mandatory)][string]$OutputPath,
    [string]$PythonPath = 'python'
)

$ErrorActionPreference = 'Stop'
$template = (Resolve-Path -LiteralPath $TemplatePath).ProviderPath
$planFile = (Resolve-Path -LiteralPath $FillPlanPath).ProviderPath
$output = $ExecutionContext.SessionState.Path.GetUnresolvedProviderPathFromPSPath($OutputPath)
if ([IO.Path]::GetExtension($output) -ne '.xlsm' -or (Test-Path -LiteralPath $output)) {
    throw 'Choose a new .xlsm output path. The original workbook and previous versions are retained.'
}

if ([IO.Path]::GetExtension($template) -ne '.xlsm') {
    throw 'Use the selected Amazon .xlsm as the working template.'
}
$stagingBase = Join-Path ([IO.Path]::GetDirectoryName($output)) ('.listing-' + [guid]::NewGuid().ToString('N'))
$staging = $stagingBase + '.xlsm'
$stagedPlan = $stagingBase + '.json'
$excel = $null
$book = $null

function Assert-SavedValues {
    param($Sheet, $Values, $Cleared, $Notes)
    foreach ($entry in $Values.GetEnumerator()) {
        $cell = $Sheet.Range($entry.Key)
        $actual = $cell.Value2
        if ($cell.HasFormula -or
            ($entry.Value -is [string] -and ($actual -isnot [string] -or $actual -cne $entry.Value)) -or
            ($entry.Value -isnot [string] -and ($actual -isnot [double] -or $actual -ne [double]$entry.Value))) {
            throw "Saved value differs at $($entry.Key)."
        }
    }
    foreach ($address in $Cleared) {
        if ($null -ne $Sheet.Range($address).Value2) {
            throw "Saved value was not cleared at $address."
        }
    }
    foreach ($entry in $Notes.GetEnumerator()) {
        $note = $Sheet.Range($entry.Key).Comment
        if ($null -eq $note -or $note.Text() -cne $entry.Value) {
            throw "Saved candidate note differs at $($entry.Key)."
        }
    }
}

try {
    [IO.File]::Copy($template, $staging)
    [IO.File]::Copy($planFile, $stagedPlan)
    $reportText = & $PythonPath (Join-Path $PSScriptRoot 'amazon_template_rules.py') $staging --check $stagedPlan
    if ($LASTEXITCODE -ne 0) {
        throw ($reportText -join [Environment]::NewLine)
    }
    $report = $reportText | Out-String | ConvertFrom-Json -AsHashtable
    $plan = Get-Content -LiteralPath $stagedPlan -Raw -Encoding UTF8 | ConvertFrom-Json -AsHashtable
    $notes = $report['notes_below']
    $excel = New-Object -ComObject Excel.Application
    $excel.Visible = $false
    $excel.DisplayAlerts = $false
    $excel.EnableEvents = $false
    $excel.AutomationSecurity = 3
    $books = $excel.Workbooks
    $book = $books.Open($staging, 0, $false)
    if ($book.ReadOnly) {
        throw 'Excel opened the revision copy read-only.'
    }
    $sheet = $book.Worksheets.Item('Template')
    foreach ($address in $plan['clear']) {
        $null = $sheet.Range($address).ClearContents()
    }
    foreach ($entry in $plan['values'].GetEnumerator()) {
        $cell = $sheet.Range($entry.Key)
        if ($entry.Value -is [string]) {
            $cell.Value2 = "'" + $entry.Value
        } else {
            $cell.Value2 = [double]$entry.Value
        }
    }
    $notePrefix = '候选 · 待确认 | '
    foreach ($address in (@($plan['values'].Keys) + @($plan['clear']))) {
        if (-not $address) { continue }
        $noteAddress = $address -replace '8$', '9'
        $cell = $sheet.Range($noteAddress)
        $note = $cell.Comment
        if ($null -ne $note -and $note.Text().StartsWith($notePrefix, [StringComparison]::Ordinal)) {
            $note.Delete()
            $note = $null
        }
        if ($notes.Contains($noteAddress)) {
            if ($null -ne $note) {
                throw "An existing note at $noteAddress needs review before adding a candidate."
            }
            $null = $cell.AddComment($notes[$noteAddress])
        }
    }
    $book.Save()
    $book.Close($false)
    $book = $null
    $book = $books.Open($staging, 0, $true)
    Assert-SavedValues ($book.Worksheets.Item('Template')) $plan['values'] $plan['clear'] $notes
    $book.Close($false)
    $book = $null
    [IO.File]::Move($staging, $output)
    [pscustomobject]@{
        output = $output
        status = $report['status']
        review = $report['review']
        sha256 = (Get-FileHash -LiteralPath $output -Algorithm SHA256).Hash.ToLowerInvariant()
    } | ConvertTo-Json -Depth 4
} finally {
    if ($null -ne $book) {
        $book.Close($false)
    }
    if ($null -ne $excel) {
        $excel.Quit()
    }
    foreach ($temporaryFile in ($staging, $stagedPlan)) {
        if (Test-Path -LiteralPath $temporaryFile) {
            Remove-Item -LiteralPath $temporaryFile -Force
        }
    }
}
