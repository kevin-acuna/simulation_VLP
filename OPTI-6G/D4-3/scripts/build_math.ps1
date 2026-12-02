# Turns the placeholders written by write_sections.py (UnicodeMath between U+27E6 and U+27E7) into native Word
# equations (OMaths.BuildUp) and optionally exports a PDF for checking.
param([Parameter(Mandatory)][string]$DocxPath, [string]$PdfPath)
$ErrorActionPreference = 'Stop'
$L = [string][char]0x27E6; $R = [string][char]0x27E7
$word = New-Object -ComObject Word.Application
$word.Visible = $false
$word.DisplayAlerts = 0
try {
    $doc = $word.Documents.Open((Resolve-Path $DocxPath).Path)
    $n = 0
    while ($true) {
        $rng = $doc.Content
        if (-not $rng.Find.Execute($L)) { break }
        $start = $rng.Start
        $r2 = $doc.Range($start, $doc.Content.End)
        if (-not $r2.Find.Execute($R)) { throw "unclosed placeholder at $start" }
        $mr = $doc.Range($start, $r2.End)
        $t = $mr.Text
        $mr.Text = $t.Substring(1, $t.Length - 2)
        $eq = $doc.OMaths.Add($mr)
        $eq.OMaths.Item(1).BuildUp()
        $n++
    }
    Write-Output "equations built: $n"
    $doc.Save()
    if ($PdfPath) { $doc.ExportAsFixedFormat($PdfPath, 17); Write-Output "pdf: $PdfPath" }
    try { $doc.Close() } catch {}
} finally { try { $word.Quit() } catch {} }
