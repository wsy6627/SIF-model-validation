function fixed_soil
% A black, unit-LAI absorbing sheet prescribes D at the soil interface.
% No inference on the upward boundary or on canopy discretization.
c = define_constants;
canopy = struct('nlayers',1,'LAI',1,'lidf',1);
leaf = struct('rho_thermal',0,'tau_thermal',0);
gap = struct('Ps',[0.5;0.25]);
rad = struct('Xdd',0,'Xsd',0,'Xss',0,'R_sd',[0;0], ...
             'rho_dd',0,'tau_dd',0);
fid = fopen('fixed.csv','w');
fprintf(fid,'r,leaf_K,shade_K,sun_K,D,U,net_shade,net_sun,leaf_shade,leaf_sun,top\n');
for r = [0 .02 .06 .10 1]
    soil.rs_thermal = r;
    rad.R_dd = [0;r];
    for t = [280 300 320]
        for ts = [300 290 310;300 310 290]
            out = RTMt_sb(c,rad,soil,leaf,canopy,gap,t-c.C2K,t-c.C2K,ts(2)-c.C2K,ts(1)-c.C2K,0);
            assert(abs(out.Emint(2) - c.sigmaSB*t^4) < 1e-10);
            a = [r,t,ts',out.Emint(2),out.Eplut(2),out.Rnhst,out.Rnust,out.Rnhct,out.Rnuct,out.Eoutte];
            fprintf(fid,[repmat('%.17g,',1,numel(a)-1),'%.17g\n'],a);
        end
    end
end
fclose(fid);
end
