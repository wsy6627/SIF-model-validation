$ErrorActionPreference = 'Stop'

$cases = [ordered]@{
    'control' = @{ simulation = 0 }
    'S3-no-full-spectra' = @{ simulation = 0; save_spectral = 0 }
}
git -C model rev-parse HEAD | Set-Content run-context.txt
Get-FileHash -LiteralPath scripts/S3.patch | Format-List | Out-String | Add-Content run-context.txt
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
    if ((Get-FileHash -LiteralPath "$folder/SCOPE.m").Hash -ne (Get-FileHash -LiteralPath 'model/SCOPE.m').Hash) {
        throw "Upstream source differs in $($case.Key)"
    }
    git apply --ignore-space-change --directory="cases/$($case.Key)" -- scripts/S3.patch
    if ($LASTEXITCODE) { throw "S3 patch did not apply to $($case.Key)" }
    if ((Get-FileHash -LiteralPath "$folder/src/IO/bin_to_csv.m").Hash -eq (Get-FileHash -LiteralPath 'model/src/IO/bin_to_csv.m').Hash) {
        throw "S3 patch did not change the output writer in $($case.Key)"
    }
}
