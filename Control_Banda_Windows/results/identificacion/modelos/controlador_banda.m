
clear;
clc;
close all;

%% Parametros experimentales de la planta
K = 4.1689;
Ts = 0.033405;
Vdead = 3.866;
Vmax = 6;

%% Funcion de transferencia
s = tf('s');
G = K/s;

%% Controlador proporcional
Kp = 0.5;
C = tf(Kp);

%% Lazo cerrado continuo
T = feedback(C*G, 1);

disp('Funcion de transferencia de la planta:');
G

disp('Controlador proporcional:');
C

disp('Sistema en lazo cerrado:');
T

%% Caracteristicas del sistema
disp('Caracteristicas de la respuesta:');
stepinfo(T)

disp('Polos en lazo cerrado:');
pole(T)

%% Modelo discreto
Gd = c2d(G, Ts, 'zoh');
Td = feedback(Kp*Gd, 1);

disp('Planta discreta:');
Gd

disp('Lazo cerrado discreto:');
Td

%% Simulacion lineal ideal
referencia = 13.5;
t = 0:Ts:8;

figure;
step(referencia*T, t);
grid on;
hold on;
yline(referencia, '--r', 'Referencia');
title('Control proporcional - Banda transportadora');
xlabel('Tiempo (s)');
ylabel('Posicion (cm)');

%% Simulacion con saturacion y zona muerta
tolerancia = 0.5;

x = zeros(size(t));
u = zeros(size(t));
pwm = zeros(size(t));
error = zeros(size(t));

for k = 1:length(t)-1

    error(k) = referencia - x(k);

    if abs(error(k)) <= tolerancia
        u(k) = 0;
    else
        uef_cmd = Kp*error(k);

        % Compensacion de zona muerta
        u(k) = sign(uef_cmd)* ...
            min(Vmax, abs(uef_cmd) + Vdead);
    end

    % PWM de 8 bits
    pwm(k) = round(255*abs(u(k))/Vmax);

    % Voltaje estimado despues de cuantizar
    u(k) = sign(u(k))*Vmax*pwm(k)/255;

    % Zona muerta de la planta
    uef = sign(u(k))*max(abs(u(k))-Vdead, 0);

    % Modelo discreto de posicion
    x(k+1) = x(k) + K*Ts*uef;
end

error(end) = referencia - x(end);

%% Graficas del controlador
figure;

subplot(3,1,1);
plot(t,x,'b','LineWidth',1.8);
hold on;
yline(referencia,'--r');
yline(referencia+tolerancia,':k');
yline(referencia-tolerancia,':k');
grid on;
ylabel('Posicion (cm)');
title('Control de posicion con saturacion y zona muerta');

subplot(3,1,2);
stairs(t,u,'LineWidth',1.5);
grid on;
ylabel('Voltaje (V)');
ylim([-6.5 6.5]);

subplot(3,1,3);
stairs(t,100*pwm/255,'LineWidth',1.5);
grid on;
ylabel('PWM (%)');
xlabel('Tiempo (s)');
ylim([0 105]);

%% Guardar parametros del controlador
save('controlador_banda.mat', ...
    'G','Gd','C','T','Td','Kp','Ts', ...
    'Vdead','Vmax','tolerancia');
