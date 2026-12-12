$ErrorActionPreference = 'Stop'
$base = 'B','R','uniform','flat','gradient'
$copies = @{}
git -C model rev-parse HEAD | Set-Content run-context.txt
Get-FileHash -LiteralPath scripts/lite.patch,scripts/S4.patch,scripts/S6.patch,scripts/ebal-diagnostics.patch | ForEach-Object {
    "$($_.Hash)  $(Split-Path -Leaf $_.Path)"
} | Add-Content run-context.txt
foreach ($name in $base) {
    foreach ($mode in 'before','after') {
        $label = "$name-$mode"
        $folder = Join-Path 'cases' $label
        New-Item -ItemType Directory -Path $folder | Out-Null
        foreach ($item in 'SCOPE.m','soltir_tp7.m','set_parameter_filenames.csv','src','input') {
            Copy-Item -LiteralPath "model/$item" -Destination $folder -Recurse
        }
        Copy-Item -LiteralPath scripts/trace_layers.m,scripts/trace_temperatures.m -Destination "$folder/src/supporting"
        $options = Join-Path $folder 'input/setoptions.csv'
        $text = [IO.File]::ReadAllText($options).Replace('1,verify','0,verify').Replace('1,saveCSV','0,saveCSV')
        if ($name -ne 'uniform') {
            $text = $text.Replace('0,mSCOPE','1,mSCOPE')
            $files = Join-Path $folder 'input/filenames.csv'
            [IO.File]::WriteAllText($files,[IO.File]::ReadAllText($files).Replace('mSCOPE_csv,','mSCOPE_csv,input_mSCOPE_timeseries.csv'))
            $layers = Join-Path $folder 'input/dataset for_verification/input_mSCOPE_timeseries.csv'
            Copy-Item -LiteralPath "$folder/input/dataset mSCOPE_ts/input_mSCOPE_timeseries.csv" -Destination $layers
            if ($name -in 'flat','gradient') {
                $rows = [IO.File]::ReadAllLines($layers)
                $cab = [Array]::IndexOf($rows[0].Split(','),'pCab')
                if ($cab -lt 0) { throw 'pCab missing' }
                $values = if ($name -eq 'flat') { '40','40','40' } else { '80','40','20' }
                for ($j=1; $j -lt $rows.Count; $j++) {
                    $cells = $rows[$j].Split(',')
                    for ($layer=0; $layer -lt 3; $layer++) { $cells[$cab+$layer] = $values[$layer] }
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
        if ($mode -eq 'before') { $copies[$name]=$rows -join "\n" }
        elseif (($rows -join "\n") -cne $copies[$name]) { throw "$name pair uses different inputs" }
        foreach ($patch in @('S6.patch','ebal-diagnostics.patch')) {
            git apply --unidiff-zero --ignore-space-change --directory="cases/$label" -- "scripts/$patch"
            if ($LASTEXITCODE) { throw "$patch failed in $label" }
        }
        if ($name -ne 'B') {
            git apply --ignore-space-change --directory="cases/$label" -- scripts/S4.patch
            if ($LASTEXITCODE) { throw "S4 failed in $label" }
        }
        if ($mode -eq 'after') {
            git apply --ignore-space-change --directory="cases/$label" -- scripts/lite.patch
            if ($LASTEXITCODE) { throw "lite patch failed in $label" }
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
}
