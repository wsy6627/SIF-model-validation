$ErrorActionPreference = 'Stop'
foreach ($case in @('S1-fluorescence-2','S5-vertical-profiles')) {
    $folder = Join-Path 'cases' $case
    New-Item -ItemType Directory -Path $folder | Out-Null
    foreach ($entry in 'SCOPE.m','soltir_tp7.m','set_parameter_filenames.csv','src','input') {
        Copy-Item -LiteralPath "model/$entry" -Destination $folder -Recurse
    }
    [IO.File]::WriteAllText((Join-Path $folder 'set_parameter_filenames.csv'),'setoptions.csv, filenames.csv, input_data_default.csv')
    $options = Join-Path $folder 'input/setoptions.csv'
    $s = [IO.File]::ReadAllText($options).Replace('1,verify','0,verify').Replace('1,saveCSV','0,saveCSV').Replace('1,simulation','0,simulation')
    if ($case -eq 'S1-fluorescence-2') {
        $s = $s.Replace('0,Fluorescence_model','2,Fluorescence_model')
    } else {
        $s = $s.Replace('0,calc_vert_profiles','1,calc_vert_profiles')
    }
    [IO.File]::WriteAllText($options,$s)
}
