function identificar(modo, dz)
% identificar('sim') o identificar('real', umbral_medido_en_rampas)
% Modelo lineal con voltaje terminal; adicionalmente modelo con zona muerta.
if nargin<1, modo='real'; end
if nargin<2, dz=2.5; end % Aproximación previa; sustituir por umbral experimental.
assert(any(strcmp(modo,{'sim','real'})), 'Modo no válido');
assert(exist('procest','file')~=0 && exist('tfest','file')~=0, ...
    'Instale System Identification Toolbox');
fprintf('MATLAB %s\n',version); ver('ident');
try, idproc('P1ID'); tipo='P1ID'; catch, idproc('P1DI'); tipo='P1DI'; end
fprintf('Tipo disponible: %s\n',tipo);
project_root=fileparts(fileparts(fileparts(mfilename('fullpath'))));
root=fullfile(project_root,'results','identificacion','datos',modo);
A=listar(fullfile(root,'ajuste')); V=listar(fullfile(root,'validacion'));
assert(~isempty(A)&&~isempty(V),'Faltan corridas independientes');
% Ts común, calculado únicamente con FPS medidos de ajuste (para merge).
fps=zeros(numel(A),1);
for k=1:numel(A), m=meta(A{k}); fps(k)=m.fps_medido; end
Ts=1/median(fps); fprintf('Ts común = %.6f s\n',Ts);
for compensar=[false true]
    Z=cell(size(A)); for k=1:numel(A), Z{k}=cargar(A{k},Ts,compensar,dz); end
    z=merge(Z{:});
    if compensar, etiqueta='efectivo'; else, etiqueta='terminal'; end
    fprintf('\nEntrada: %s\n',etiqueta);
    % Inicializaciones genéricas: no fijar los parámetros que se desean estimar.
    mp=idproc(tipo); mp.Kp=2; mp.Tp1=0.03; mp.Td=0.03;
    mp.Structure.Tp1.Minimum=1e-5; mp.Structure.Td.Minimum=0;
    mp.Structure.Td.Maximum=0.5;
    G1=procest(z,mp,procestOptions('InitialCondition','zero'));
    mi=idtf(2,[1 0],'IODelay',0.03);
    mi.Structure.Denominator.Free=[false false]; % integrador EXACTO
    mi.Structure.IODelay.Free=true; mi.Structure.IODelay.Minimum=0;
    mi.Structure.IODelay.Maximum=0.5;
    G2=tfest(z,mi,tfestOptions('InitialCondition','zero','EnforceStability',false));
    disp(G1); disp(G2);
    fprintf('P1ID: K=%.5f, tau=%.5f, L=%.5f\n',G1.Kp,G1.Tp1,G1.Td);
    fprintf('Integrador: K=%.5f, L=%.5f\n',G2.Numerator,G2.IODelay);
    opts=compareOptions('InitialCondition','z'); fit=zeros(numel(V),2);
    for k=1:numel(V)
        zv=cargar(V{k},Ts,compensar,dz);
        [~,f1]=compare(zv,G1,Inf,opts); [~,f2]=compare(zv,G2,Inf,opts);
        fit(k,:)=[f1 f2]; [~,nom]=fileparts(V{k});
        fprintf('%s: P1ID %.2f%% | I+D %.2f%%\n',nom,f1,f2);
        figure('Name',[etiqueta ' - ' nom]); compare(zv,G1,G2,Inf,opts);
    end
    fprintf('Promedio validación: %.2f%% | %.2f%%\n',mean(fit,1));
    % idproc se convierte antes de c2d. tf evita discretizar el modelo de ruido.
    G1d=c2d(tf(G1),Ts,'zoh'); G2d=c2d(tf(G2),Ts,'zoh');
    disp(G1d); disp(G2d);
    save(fullfile(root,['modelos_' etiqueta '.mat']),'G1','G2','G1d','G2d','Ts','fit','dz','V');
end
end

function paths=listar(folder)
files=dir(fullfile(folder,'*.xlsx')); paths={};
for i=1:numel(files)
    n=files(i).name;
    if contains(n,'_ordenes') || startsWith(n,'deadzone'), continue; end
    p=fullfile(folder,n); m=meta(p);
    if strcmp(m.estado,'completo'), paths{end+1}=p; else, warning('Omitido: %s',p); end %#ok<AGROW>
end
end

function m=meta(p)
m=jsondecode(fileread([p(1:end-5) '.json']));
end

function z=cargar(p,Ts,compensar,dz)
T=readtable(p,'Sheet','Datos'); good=T.valido==1 & isfinite(T.x_cm) & isfinite(T.t_s);
t=T.t_s(good); x=T.x_cm(good);
assert(numel(t)>10 && all(diff(t)>0),'Datos insuficientes o tiempos repetidos: %s',p);
assert(max(diff(t))<=4*Ts,'Hueco demasiado largo; no interpolar: %s',p);
fprintf('%s: descartados %d cuadros; interpolación lineal explícita de x.\n',p,height(T)-nnz(good));
% Excluir abortos y comprobar que todos los comandos fueron confirmados en real.
O=readtable(p,'Sheet','Ordenes'); m=meta(p);
if ~m.sim
    assert(all(isfinite(O.ack_t_s(2:end))),'Hay órdenes sin ACK: %s',p);
end
[ot,ix]=unique(O.t_s,'last'); ov=O.u_V_est(ix);
assert(t(1)>=ot(1),'Falta entrada inicial');
tq=(t(1):Ts:t(end)+1e-10)'; tq=tq(tq<=t(end)+1e-10);
xq=interp1(t,x,tq,'linear','extrap');
% Redondeo numérico de tiempos; no anticipa órdenes más de 1 ns.
uq=interp1(ot,ov,tq+1e-9,'previous','extrap');
if compensar, uq=sign(uq).*max(abs(uq)-dz,0); end
% El estado del integrador inicia en la posición inicial, no en cero absoluto.
yq=xq-mean(x(t<=t(1)+0.3));
z=iddata(yq,uq,Ts); z.InterSample='zoh'; z.TimeUnit='seconds';
z.InputName={'Voltaje'}; z.InputUnit={'V'}; z.OutputName={'Posicion relativa'}; z.OutputUnit={'cm'};
end
