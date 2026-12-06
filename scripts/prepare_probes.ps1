$ErrorActionPreference = 'Stop'

$cases = [ordered]@{
    'S4-layered-time-series' = @{ simulation = 1; saveCSV = 0; mSCOPE = 1 }
    'S4-short-layered-time-series' = @{ simulation = 1; saveCSV = 0; mSCOPE = 1 }
    'S6-original-layered' = @{ simulation = 1; saveCSV = 0; mSCOPE = 1 }
}
git -C model rev-parse HEAD | Set-Content run-context.txt
Get-FileHash -LiteralPath scripts/S6.patch | Format-List | Out-String | Add-Content run-context.txt
foreach ($case in $cases.GetEnumerator()) {
    $folder = Join-Path 'cases' $case.Key
    New-Item -ItemType Directory -Path $folder | Out-Null
    foreach ($item in 'SCOPE.m','soltir_tp7.m','set_parameter_filenames.csv','src','input') {
        Copy-Item -LiteralPath "model/$item" -Destination $folder -Recurse
    }
    $values = $case.Value
    $values['verify'] = 0
    $options = Join-Path $folder 'input/setoptions.csv'
    $lines = [IO.File]::ReadAllLines($options)
    foreach ($option in $values.GetEnumerator()) {
        $found = @($lines | Where-Object { ($_ -split ',', 2)[1] -ceq $option.Key })
        if ($found.Count -ne 1) { throw "Unexpected option row: $($option.Key)" }
        $index = [Array]::IndexOf($lines, $found[0])
        $lines[$index] = "$($option.Value),$($option.Key)"
    }
    [IO.File]::WriteAllLines($options, $lines)
    if ($values.simulation -eq 0) {
        'setoptions.csv, filenames.csv, input_data_default.csv' |
            Set-Content -LiteralPath "$folder/set_parameter_filenames.csv"
    } else {
        $filenames = Join-Path $folder 'input/filenames.csv'
        $names = [IO.File]::ReadAllLines($filenames)
        $index = [Array]::IndexOf($names, 'mSCOPE_csv,')
        if ($index -lt 0) { throw 'Unexpected filename configuration' }
        $names[$index] = 'mSCOPE_csv,input_mSCOPE_timeseries.csv'
        [IO.File]::WriteAllLines($filenames, $names)
        Copy-Item -LiteralPath "$folder/input/dataset mSCOPE_ts/input_mSCOPE_timeseries.csv" -Destination "$folder/input/dataset for_verification"
        if ($case.Key -eq 'S4-short-layered-time-series') {
            $parametersFile = Join-Path $folder 'input/input_data_latin_hypercube.csv'
            $parameters = [IO.File]::ReadAllText($parametersFile)
            $endDate = [regex]'(?m)^endDOY,20300101(?=,)'
            if ($endDate.Matches($parameters).Count -ne 1) { throw 'Unexpected end date row' }
            [IO.File]::WriteAllText($parametersFile, $endDate.Replace($parameters, 'endDOY,20200102'))
        }
    }
    if ((Get-FileHash -LiteralPath "$folder/SCOPE.m").Hash -ne (Get-FileHash -LiteralPath 'model/SCOPE.m').Hash) {
        throw "Upstream source differs in $($case.Key)"
    }
    if ($case.Key -ne 'S6-original-layered') {
        git apply --ignore-space-change --directory="cases/$($case.Key)" -- scripts/S6.patch
        if ($LASTEXITCODE) { throw "S6 patch did not apply to $($case.Key)" }
    }
}
