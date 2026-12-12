function p=profile09(p,profile)
if strcmp(profile,'s4'), return; end
p.pCab=[20 40 60];
switch profile
    case 'A', p.pLAI=[1 4 1];
    case 'reverse', p.pLAI=[1 4 1]; p.pCab=[60 40 20];
    case 'Q', p.pLAI=[1.5 3 1.5];
    case 'uniform', p.pLAI=[1.059 3.874 1.067]; p.pCab=[40 40 40];
    case 'thin', p.pLAI=[1 0.02 4.98]; p.pCab=[20 80 40];
    case 'fraction', p.pLAI=[1.059 3.874 1.067];
    case 'zero', p.pLAI=[2 4 0];
    case 'strong', p.pLAI=[1.06 3.88 1.06]; p.pCab=[5 90 5];
    case 'twins'
        p.nly=4; p.pLAI=[1.02 0.02 0.02 4.94]; p.pCab=[5 90 10 65];
        for field={'pCca','pCdm','pCw','pCs','pN'}
            v=p.(field{1}); p.(field{1})=v([1 2 2 3]);
        end
    otherwise, error('profile');
end
p.totLAI=sum(p.pLAI);
end
