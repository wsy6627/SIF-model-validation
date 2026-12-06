$ErrorActionPreference = 'Stop'

function Set-Row($file, $key, $replacement) {
    $lines = [IO.File]::ReadAllLines($file)
    $found = @($lines | Where-Object { ($_ -split ',', 2)[0] -ceq $key })
    if ($found.Count -ne 1) { throw "Unexpected row $key in $file" }
    $index = [Array]::IndexOf($lines, $found[0])
    $lines[$index] = $replacement
    [IO.File]::WriteAllLines($file, $lines)
}

$cases = [ordered]@{
    'control-original' = @{ simulation = 1 }
    'control-patched' = @{ simulation = 1 }
    'first-missing-original' = @{ simulation = 1 }
    'first-missing-patched' = @{ simulation = 1 }
    'middle-missing-original' = @{ simulation = 1 }
    'middle-missing-patched' = @{ simulation = 1 }
}
git -C model rev-parse HEAD | Set-Content run-context.txt
foreach ($case in $cases.GetEnumerator()) {
    $folder = Join-Path 'cases' $case.Key
    New-Item -ItemType Directory -Path $folder | Out-Null
    foreach ($item in 'SCOPE.m','soltir_tp7.m','set_parameter_filenames.csv','src','input') {
        Copy-Item -LiteralPath "model/$item" -Destination $folder -Recurse
    }
    $values = $case.Value
    $values['verify'] = 0
    $values['saveCSV'] = 0
    if (-not $values.ContainsKey('simulation')) { $values['simulation'] = 0 }
    $options = Join-Path $folder 'input/setoptions.csv'
    $lines = [IO.File]::ReadAllLines($options)
    foreach ($option in $values.GetEnumerator()) {
        $found = @($lines | Where-Object { ($_ -split ',', 2)[1] -ceq $option.Key })
        if ($found.Count -ne 1) { throw "Unexpected option row: $($option.Key)" }
        $index = [Array]::IndexOf($lines, $found[0])
        $lines[$index] = "$($option.Value),$($option.Key)"
    }
    [IO.File]::WriteAllLines($options, $lines)
    $filenames = Join-Path $folder 'input/filenames.csv'
    $parametersName = if ($values.simulation -eq 1) { 'input_data_latin_hypercube.csv' } else { 'input_data_default.csv' }
    $parameters = Join-Path $folder "input/$parametersName"
    "setoptions.csv, filenames.csv, $parametersName" | Set-Content -LiteralPath "$folder/set_parameter_filenames.csv"
    if ($values.simulation -eq 1) {
        Set-Row $parameters 'endDOY' 'endDOY,20200103'
    }

    if ($case.Key -like '*missing*') {
        $series = Join-Path $folder 'input/dataset for_verification/input_data_latin_hypercube_ts.csv'
        $rows = @(Get-Content -LiteralPath $series -TotalCount 4)
        $index = [Array]::IndexOf($rows[0].Split(','), 'Rin')
        $step = if ($case.Key.StartsWith('first-')) { 1 } else { 2 }
        $cells = $rows[$step].Split(',')
        $cells[$index] = '-9999'
        $rows[$step] = $cells -join ','
        [IO.File]::WriteAllLines($series, $rows)
    }
    if ($case.Key.EndsWith('-patched')) {
        git apply --unidiff-zero --ignore-space-change --directory="cases/$($case.Key)" -- scripts/S8.patch
        if ($LASTEXITCODE) { throw "S8 patch did not apply to $($case.Key)" }
    }
    $caseRoot = (Resolve-Path $folder).Path
    $caseFiles = @(Get-Item "$folder/set_parameter_filenames.csv") + @(Get-ChildItem "$folder/input" -File -Recurse)
    $caseFiles | ForEach-Object {
        $relative = [IO.Path]::GetRelativePath($caseRoot,$_.FullName).Replace('\','/')
        '{0}  {1}' -f (Get-FileHash -LiteralPath $_.FullName).Hash.ToLowerInvariant(), $relative
    } | Set-Content -LiteralPath "$folder/input.sha256"
}
