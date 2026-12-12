$ErrorActionPreference = 'Stop'
$base = 'long','base','equal','perturbed','single','batch'
git -C model rev-parse HEAD | Set-Content run-context.txt
Get-FileHash -LiteralPath scripts/lite.patch,scripts/S7.patch,scripts/S4.patch,scripts/S6.patch,scripts/ebal-diagnostics.patch | ForEach-Object {
    "$($_.Hash)  $(Split-Path -Leaf $_.Path)"
} | Add-Content run-context.txt
foreach ($name in $base) {
    $label = "$name-after"
    $folder = Join-Path 'cases' $label
    New-Item -ItemType Directory -Path $folder | Out-Null
    foreach ($item in 'SCOPE.m','soltir_tp7.m','set_parameter_filenames.csv','src','input') {
        Copy-Item -LiteralPath "model/$item" -Destination $folder -Recurse
    }
    Copy-Item -LiteralPath scripts/trace_layers.m,scripts/trace_temperatures.m -Destination "$folder/src/supporting"
    $options = Join-Path $folder 'input/setoptions.csv'
    $text = [IO.File]::ReadAllText($options).Replace('1,verify','0,verify').Replace('1,saveCSV','0,saveCSV')
    $text = $text.Replace('0,mSCOPE','1,mSCOPE')
    if ($name -in 'single','batch') {
        $text = $text.Replace('1,simulation','0,simulation')
        $params = Join-Path $folder 'set_parameter_filenames.csv'
        [IO.File]::WriteAllText($params,[IO.File]::ReadAllText($params).Replace('input_data_latin_hypercube.csv','input_data_default.csv'))
        if ($name -eq 'batch') {
            $path = Join-Path $folder 'input/input_data_default.csv'
            $lines = [IO.File]::ReadAllLines($path)
            if ($lines[57] -notmatch '^Rin,') { throw 'Unexpected Rin row' }
            $lines[57] = 'Rin,600,590'
            [IO.File]::WriteAllLines($path,$lines)
        }
        git apply --ignore-space-change --directory="cases/$label" -- scripts/S7.patch
        if ($LASTEXITCODE) { throw "S7 failed in $label" }
    } else {
        $files = Join-Path $folder 'input/filenames.csv'
        [IO.File]::WriteAllText($files,[IO.File]::ReadAllText($files).Replace('mSCOPE_csv,','mSCOPE_csv,input_mSCOPE_timeseries.csv'))
        $layers = Join-Path $folder 'input/dataset for_verification/input_mSCOPE_timeseries.csv'
        Copy-Item -LiteralPath "$folder/input/dataset mSCOPE_ts/input_mSCOPE_timeseries.csv" -Destination $layers
        if ($name -ne 'long') {
            $params = Join-Path $folder 'input/input_data_latin_hypercube.csv'
            $text0=[IO.File]::ReadAllText($params)
            $pattern=[regex]'(?m)^endDOY,20300101(?=,)'
            if ($pattern.Matches($text0).Count -ne 1) { throw 'Unexpected end date row' }
            [IO.File]::WriteAllText($params,$pattern.Replace($text0,'endDOY,20200102'))
        }
        if ($name -in 'equal','perturbed') {
            $rows = [IO.File]::ReadAllLines($layers)
            $fields = $rows[0].Split(',')
            $dry = [Array]::IndexOf($fields,'pCdm')
            $water = [Array]::IndexOf($fields,'pCw')
            if ($dry -lt 0 -or $water -lt 0) { throw 'Layer fields missing' }
            for ($j=1; $j -lt $rows.Count; $j++) {
                $cells = $rows[$j].Split(',')
                if ($name -eq 'equal') {
                    for ($layer=0; $layer -lt 3; $layer++) { $cells[$dry+$layer] = $cells[$water+$layer] }
                } else { $cells[$dry+1] = '0.018' }
                $rows[$j] = $cells -join ','
            }
            [IO.File]::WriteAllLines($layers,$rows)
        }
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
    $driver = Join-Path $folder 'SCOPE.m'
    $text = [IO.File]::ReadAllText($driver)
    $anchors = [ordered]@{
        '        %% energy balance' = '        trace_layers(k,rad,gap,spectral,atmo,soil,leafopt,canopy,angles,constants,meteo,options);'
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
