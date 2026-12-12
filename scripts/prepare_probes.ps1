$ErrorActionPreference = 'Stop'
$base = 'uniform-sb','layered-sb','uniform-planck','layered-planck'
git -C model rev-parse HEAD | Set-Content run-context.txt
Get-FileHash -LiteralPath scripts/lite.patch,scripts/hemi-pi.patch,scripts/S4.patch,scripts/S6.patch,scripts/ebal-diagnostics.patch | ForEach-Object {
    "$($_.Hash)  $(Split-Path -Leaf $_.Path)"
} | Add-Content run-context.txt
foreach ($name in $base) {
  foreach ($variant in "before","after") {
    $label = "$name-$variant"
    $folder = Join-Path 'cases' $label
    New-Item -ItemType Directory -Path $folder | Out-Null
    foreach ($item in 'SCOPE.m','soltir_tp7.m','set_parameter_filenames.csv','src','input') {
        Copy-Item -LiteralPath "model/$item" -Destination $folder -Recurse
    }
    Copy-Item -LiteralPath scripts/trace_spectra.m,scripts/trace_temperatures.m -Destination "$folder/src/supporting"
    $options = Join-Path $folder 'input/setoptions.csv'
    $text = [IO.File]::ReadAllText($options).Replace('1,verify','0,verify').Replace('1,saveCSV','0,saveCSV')
    if ($name.EndsWith('-sb')) {
        if (!$text.Contains('1,calc_planck')) { throw 'Missing calc_planck' }
        $text = $text.Replace('1,calc_planck','0,calc_planck')
    }
    if ($name.StartsWith('layered-')) {
        $text = $text.Replace('0,mSCOPE','1,mSCOPE')
        $files = Join-Path $folder 'input/filenames.csv'
        [IO.File]::WriteAllText($files,[IO.File]::ReadAllText($files).Replace('mSCOPE_csv,','mSCOPE_csv,input_mSCOPE_timeseries.csv'))
        Copy-Item -LiteralPath "$folder/input/dataset mSCOPE_ts/input_mSCOPE_timeseries.csv" -Destination "$folder/input/dataset for_verification/input_mSCOPE_timeseries.csv"
    }
    [IO.File]::WriteAllText($options,$text)
    $inputHashes = Join-Path $folder 'input.sha256'
    $filesToHash = @(Get-ChildItem -LiteralPath "$folder/input" -File -Recurse)
    $filesToHash += Get-Item -LiteralPath "$folder/set_parameter_filenames.csv"
    $rows = $filesToHash | ForEach-Object {
        "$((Get-FileHash -LiteralPath $_.FullName).Hash)  $([IO.Path]::GetRelativePath((Resolve-Path $folder).Path,$_.FullName).Replace('\','/'))"
    } | Sort-Object
    [IO.File]::WriteAllLines($inputHashes,$rows)
    foreach ($patch in @('S6.patch','ebal-diagnostics.patch','S4.patch','lite.patch')) {
        git apply --unidiff-zero --ignore-space-change --directory="cases/$label" -- "scripts/$patch"
        if ($LASTEXITCODE) { throw "$patch failed in $label" }
    }
    if ($variant -eq 'after') {
        git apply --ignore-space-change --directory="cases/$label" -- scripts/hemi-pi.patch
        if ($LASTEXITCODE) { throw "Hemisphere patch failed in $label" }
    }
    $driver = Join-Path $folder 'SCOPE.m'
    $text = [IO.File]::ReadAllText($driver)
    $anchors = [ordered]@{
        '        rad.Lotot_      = rad.Lo_+rad.Lot_;' = '        trace_spectra(k,rad,thermal,spectral,options);'
        '    %% write output' = '    trace_temperatures(k,thermal);'
    }
    foreach ($anchor in $anchors.Keys) {
        $line = [regex]('(?m)^'+[regex]::Escape($anchor)+'(?=[ \t]*\r?$)')
        if ($line.Matches($text).Count -ne 1) { throw "Unexpected anchor $anchor in $label" }
        $text = $line.Replace($text,$anchors[$anchor]+[char]10+$anchor)
    }
    [IO.File]::WriteAllText($driver,$text)
    $sources = @(Get-ChildItem -LiteralPath "$folder/src" -File -Recurse)
    $sources += Get-Item -LiteralPath $driver
    $sources | ForEach-Object {
        "$((Get-FileHash -LiteralPath $_.FullName).Hash)  $([IO.Path]::GetRelativePath((Resolve-Path $folder).Path,$_.FullName).Replace('\','/'))"
    } | Sort-Object | Set-Content "$folder/source.sha256"
  }
    if (Compare-Object (Get-Content "cases/$name-before/input.sha256") (Get-Content "cases/$name-after/input.sha256")) { throw 'Different inputs' }
    $diff = Compare-Object (Get-Content "cases/$name-before/source.sha256") (Get-Content "cases/$name-after/source.sha256")
    if ($diff.Count -ne 2 -or ($diff.InputObject -notmatch '  src/RTMs/RTMt_sb\.m$')) { throw 'Unexpected source changes' }
}
