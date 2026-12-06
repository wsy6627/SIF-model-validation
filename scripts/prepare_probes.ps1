$ErrorActionPreference = 'Stop'

$cases = [ordered]@{
    'control' = @{ simulation = 0; saveCSV = 0 }
    'S2-Magnani-C3' = @{ simulation = 0; saveCSV = 0; Fluorescence_model = 1 }
    'S2-Magnani-C4' = @{ simulation = 0; saveCSV = 0; Fluorescence_model = 1 }
}
git -C model rev-parse HEAD | Set-Content run-context.txt
Get-FileHash -LiteralPath scripts/S2.patch | Format-List | Out-String | Add-Content run-context.txt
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
    'setoptions.csv, filenames.csv, input_data_default.csv' |
        Set-Content -LiteralPath "$folder/set_parameter_filenames.csv"
    if ($case.Key -eq 'S2-Magnani-C4') {
        $parametersFile = Join-Path $folder 'input/input_data_default.csv'
        $parameters = [IO.File]::ReadAllText($parametersFile)
        $type = [regex]'(?m)^Type,0(?=\r?$)'
        if ($type.Matches($parameters).Count -ne 1) { throw 'Unexpected Type row' }
        [IO.File]::WriteAllText($parametersFile, $type.Replace($parameters, 'Type,1'))
    }
    if ((Get-FileHash -LiteralPath "$folder/SCOPE.m").Hash -ne (Get-FileHash -LiteralPath 'model/SCOPE.m').Hash) {
        throw "Upstream source differs in $($case.Key)"
    }
    git apply --ignore-space-change --directory="cases/$($case.Key)" -- scripts/S2.patch
    if ($LASTEXITCODE) { throw "S2 patch did not apply to $($case.Key)" }
}
