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
    'lite-detailed' = @{ lite = 0 }
    'no-temperature-correction' = @{ applTcorr = 0 }
    'C4-empirical' = @{}
    'no-fluorescence' = @{ calc_fluor = 0 }
    'no-planck' = @{ calc_planck = 0 }
    'no-xanthophyll' = @{ calc_xanthophyllabs = 0 }
    'BSM' = @{ soilspectrum = 1 }
    'variable-soil-resistances' = @{ calc_rss_rbs = 1 }
    'no-monin-obukhov' = @{ MoninObukhov = 0 }
    'directional-BRDF' = @{ calc_directional = 1 }
    'external-LIDF' = @{}
    'optipar-2017' = @{}
    'cartesian-and-layer-threshold' = @{ simulation = 2 }
    'soil-heat-0' = @{ simulation = 1; soil_heat_method = 0 }
    'soil-heat-1' = @{ simulation = 1; soil_heat_method = 1 }
    'soil-heat-3' = @{ simulation = 1; soil_heat_method = 3 }
    'layered-single' = @{ mSCOPE = 1 }
    'layered-batch' = @{ mSCOPE = 1 }
    'time-leap-humidity-pressure' = @{ simulation = 1 }
    'time-atmosphere-paths' = @{ simulation = 1 }
    'time-missing-shortwave' = @{ simulation = 1 }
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

    switch ($case.Key) {
        'C4-empirical' { Set-Row $parameters 'Type' 'Type,1' }
        'directional-BRDF' {
            [IO.File]::WriteAllLines((Join-Path $folder 'input/directional/brdf_angles2.dat'), @('0 0','20 45','45 180'))
        }
        'external-LIDF' { Set-Row $filenames 'LIDF_file' 'LIDF_file,soybean_wildtype_leafangles.dat' }
        'optipar-2017' { Set-Row $filenames 'optipar_file' 'optipar_file,Optipar2017_ProspectD.mat' }
        'cartesian-and-layer-threshold' {
            Set-Row $parameters 'Cab' 'Cab,40,80'
            Set-Row $parameters 'Rin' 'Rin,199,200,201'
        }
        'layered-batch' { Set-Row $parameters 'Rin' 'Rin,600,590' }
        'time-leap-humidity-pressure' {
            $series = Join-Path $folder 'input/dataset for_verification/input_data_latin_hypercube_ts.csv'
            $rows = @(Get-Content -LiteralPath $series -TotalCount 4)
            $header = $rows[0].Split(',')
            $rh = [Array]::IndexOf($header, 'RH')
            $rows[0] += ',p_kpa'
            for ($i = 1; $i -le 3; $i++) {
                $cells = $rows[$i].Split(',')
                $cells[0] = (58 + $i).ToString()
                $cells[$rh] = ([double]$cells[$rh] * 100).ToString([cultureinfo]::InvariantCulture)
                $rows[$i] = ($cells -join ',') + ',100'
            }
            [IO.File]::WriteAllLines($series, $rows)
            Set-Row $parameters 'endDOY' 'endDOY,20200301'
            Set-Row $filenames 'p' 'p,p_kpa'
        }
        'time-atmosphere-paths' {
            $dataset = Join-Path $folder 'input/dataset for_verification'
            Copy-Item -LiteralPath "$folder/input/radiationdata/FLEX-S3_std.atm" -Destination $dataset
            Copy-Item -LiteralPath "$folder/input/radiationdata/example_rad_file.csv" -Destination $dataset
            $series = Join-Path $dataset 'input_data_latin_hypercube_ts.csv'
            $rows = @(Get-Content -LiteralPath $series -TotalCount 4)
            $rows[0] += ',atmos_path'
            $rows[1] += ',FLEX-S3_std.atm'
            $rows[2] += ',example_rad_file.csv'
            $rows[3] += ',FLEX-S3_std.atm'
            [IO.File]::WriteAllLines($series, $rows)
            Set-Row $filenames 'atmos_names' 'atmos_names,atmos_path'
        }
        'time-missing-shortwave' {
            $series = Join-Path $folder 'input/dataset for_verification/input_data_latin_hypercube_ts.csv'
            $rows = @(Get-Content -LiteralPath $series -TotalCount 4)
            $index = [Array]::IndexOf($rows[0].Split(','), 'Rin')
            $cells = $rows[2].Split(',')
            $cells[$index] = '-9999'
            $rows[2] = $cells -join ','
            [IO.File]::WriteAllLines($series, $rows)
        }
    }
    $caseRoot = (Resolve-Path $folder).Path
    $caseFiles = @(Get-Item "$folder/set_parameter_filenames.csv") + @(Get-ChildItem "$folder/input" -File -Recurse)
    $caseFiles | ForEach-Object {
        $relative = [IO.Path]::GetRelativePath($caseRoot,$_.FullName).Replace('\','/')
        '{0}  {1}' -f (Get-FileHash -LiteralPath $_.FullName).Hash.ToLowerInvariant(), $relative
    } | Set-Content -LiteralPath "$folder/input.sha256"
}
