$ErrorActionPreference = 'Stop'
$base = 'base','perturbed','equal','long'
$copies = @{}
git -C model rev-parse HEAD | Set-Content run-context.txt
Get-FileHash -LiteralPath scripts/S4.patch,scripts/S6.patch,scripts/ebal-diagnostics.patch | ForEach-Object {
    "$($_.Hash)  $(Split-Path -Leaf $_.Path)"
} | Add-Content run-context.txt
foreach ($name in $base) {
    foreach ($mode in 'faithful','corrected') {
        $label = "$name-$mode"
        $folder = Join-Path 'cases' $label
        New-Item -ItemType Directory -Path $folder | Out-Null
        foreach ($item in 'SCOPE.m','soltir_tp7.m','set_parameter_filenames.csv','src','input') {
            Copy-Item -LiteralPath "model/$item" -Destination $folder -Recurse
        }
        $options = Join-Path $folder 'input/setoptions.csv'
        $text = [IO.File]::ReadAllText($options).Replace('1,verify','0,verify').Replace('1,saveCSV','0,saveCSV').Replace('0,mSCOPE','1,mSCOPE')
        [IO.File]::WriteAllText($options,$text)
        $files = Join-Path $folder 'input/filenames.csv'
        [IO.File]::WriteAllText($files,[IO.File]::ReadAllText($files).Replace('mSCOPE_csv,','mSCOPE_csv,input_mSCOPE_timeseries.csv'))
        $layers = Join-Path $folder 'input/dataset for_verification/input_mSCOPE_timeseries.csv'
        Copy-Item -LiteralPath "$folder/input/dataset mSCOPE_ts/input_mSCOPE_timeseries.csv" -Destination $layers
        if ($name -ne 'long') {
            $params = Join-Path $folder 'input/input_data_latin_hypercube.csv'
            $text=[IO.File]::ReadAllText($params)
            $pattern=[regex]'(?m)^endDOY,20300101(?=,)'
            if ($pattern.Matches($text).Count -ne 1) { throw 'Unexpected end date row' }
            [IO.File]::WriteAllText($params,$pattern.Replace($text,'endDOY,20200102'))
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
        $inputHashes = Join-Path $folder 'input.sha256'
        $filesToHash = @(Get-ChildItem -LiteralPath "$folder/input" -File -Recurse)
        $filesToHash += Get-Item -LiteralPath "$folder/set_parameter_filenames.csv"
        $rows = $filesToHash | ForEach-Object {
            "$((Get-FileHash -LiteralPath $_.FullName).Hash)  $([IO.Path]::GetRelativePath((Resolve-Path $folder).Path,$_.FullName).Replace('\','/'))"
        } | Sort-Object
        [IO.File]::WriteAllLines($inputHashes,$rows)
        if ($mode -eq 'faithful') { $copies[$name]=$rows -join "\n" }
        elseif (($rows -join "\n") -cne $copies[$name]) { throw "$name pair uses different inputs" }
        foreach ($patch in @('S6.patch','ebal-diagnostics.patch')) {
            git apply --unidiff-zero --ignore-space-change --directory="cases/$label" -- "scripts/$patch"
            if ($LASTEXITCODE) { throw "$patch failed in $label" }
        }
        if ($mode -eq 'corrected') {
            git apply --ignore-space-change --directory="cases/$label" -- scripts/S4.patch
            if ($LASTEXITCODE) { throw "S4 failed in $label" }
        }
        $driver = Join-Path $folder 'SCOPE.m'
        $text = [IO.File]::ReadAllText($driver)
        $anchor = '        leafopt = fluspect_mSCOPE(mly,spectral,leafbio,optipar, nl);'
        $line = [regex]('(?m)^'+[regex]::Escape($anchor)+'(?=\r?$)')
        if ($line.Matches($text).Count -ne 1) { throw "Expected exactly one active S4 trace anchor in $label" }
        $trace = '        s4_trace(k,:) = [k,nl,mly.pCdm,mly.pCw,mly_ts.pCdm(k,:),mly_ts.pCw(k,:)];'
        [IO.File]::WriteAllText($driver,$line.Replace($text,$trace+[char]10+$anchor))
    }
}
