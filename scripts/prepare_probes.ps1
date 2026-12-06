$ErrorActionPreference = 'Stop'
function Set-Row($file, $field, $replace) {
    $lines = [IO.File]::ReadAllLines($file)
    for ($j=0; $j -lt $lines.Count; $j++) {
        if (($lines[$j] -split ',',2)[0] -ceq $field) { $lines[$j]=$replace }
    }
    [IO.File]::WriteAllLines($file,$lines)
}
foreach ($case in @('lite-detailed','vegetation-interpolation')) {
    $folder = Join-Path 'cases' $case
    New-Item -ItemType Directory -Path $folder | Out-Null
    foreach ($entry in 'SCOPE.m','soltir_tp7.m','set_parameter_filenames.csv','src','input') {
        Copy-Item -LiteralPath "model/$entry" -Destination $folder -Recurse
    }
    $options = Join-Path $folder 'input/setoptions.csv'
    $s = [IO.File]::ReadAllText($options).Replace('1,verify','0,verify').Replace('1,saveCSV','0,saveCSV')
    if ($case -eq 'lite-detailed') {
        $s=$s.Replace('1,lite','0,lite').Replace('1,simulation','0,simulation')
        [IO.File]::WriteAllText((Join-Path $folder 'set_parameter_filenames.csv'),'setoptions.csv, filenames.csv, input_data_default.csv')
        $file = Join-Path $folder 'src/fluxes/ebal.m'
        $source = [IO.File]::ReadAllText($file)
        $line = '    bcu     = b(leafbio,meteo_u,options,constants,fVu);'
        if (-not $source.Contains($line)) { throw 'ebal trace anchor unavailable' }
        $trace=@'
    trace = fopen('ebal_trace.bin','a','ieee-le');
    fwrite(trace,[Tcu(:);ecu(:);Ccu(:);meteo_u.Q(:);bcu.Ci(:);bcu.A(:);bcu.rcw(:);bcu.eta(:)],'double');
    fclose(trace);
'@
        [IO.File]::WriteAllText($file,$source.Replace($line,$line+[char]10+$trace))
    } else {
        Set-Row (Join-Path $folder 'input/input_data_latin_hypercube.csv') 'endDOY' 'endDOY,20200103'
        Set-Row (Join-Path $folder 'input/filenames.csv') 'vegetation_retrieved_csv' 'vegetation_retrieved_csv,vegetation.csv'
        [IO.File]::WriteAllLines((Join-Path $folder 'input/dataset for_verification/vegetation.csv'),@('t,Cab','20200101,36','20200103,62'))
    }
    [IO.File]::WriteAllText($options,$s)
}

