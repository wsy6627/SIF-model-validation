function leaf_reference
root = pwd;
addpath(fullfile(root,'model','src','RTMs'), fullfile(root,'model','src','IO'), ...
        fullfile(root,'model','src','supporting'));
target = fullfile(root,'reference');
mkdir(target);
diary(fullfile(target,'matlab.log'));
disp(version);
spectral = define_bands;
leafbio = struct('Cab',55.3,'Cca',17.8,'Cdm',0.00681,'Cw',0.00284, ...
                 'Cs',0.698,'Cant',0.928,'N',2.7,'fqe',0.01,'Cp',0,'Cbc',0);
for year = [2017 2021]
    names = dir(fullfile(root,'model','input','fluspect_parameters',sprintf('Optipar%d_*.mat',year)));
    optical = load(fullfile(names.folder,names.name));
    for state = [0 1]
        leafbio.V2Z = state;
        a = fluspect_B_CX(spectral,leafbio,optical.optipar);
        fid = fopen(fullfile(target,sprintf('leaf_%d_%d.bin',year,state)),'w','ieee-le');
        fwrite(fid,[a.refl(:);a.tran(:);a.kChlrel(:);a.kCarrel(:);a.Mb(:);a.Mf(:)],'double');
        fclose(fid);
    end
end
leafbio.fqe = 0;
mly = struct('nly',1,'pLAI',4.6,'pCab',leafbio.Cab,'pCca',leafbio.Cca,'pCdm',leafbio.Cdm, ...
             'pCw',leafbio.Cw,'pCs',leafbio.Cs,'pN',leafbio.N);
try
    fluspect_mSCOPE(mly,spectral,leafbio,optical.optipar,46);
catch problem
    disp(getReport(problem, 'extended', 'hyperlinks', 'off'));
    f = fopen(fullfile(target,'zero_fqe.txt'),'w');
    fprintf(f,'%s\n',getReport(problem, 'extended', 'hyperlinks', 'off'));
    fclose(f);
end
fid = fopen(fullfile(target,'support.bin'),'w','ieee-le');
fwrite(fid, [leafangles(0.447,0.337);leafangles(1.1,0); ...
    Planck([8000;10000;12000],295,0.985); ...
    satvap([-5;0;20;35])], 'double');
fclose(fid);
diary off;
end
