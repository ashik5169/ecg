clc;
clear;
close all;

% Load extracted signals
load('extracted_signals.mat');

% Assign channels
PPG = Channel_1;
ECG = Channel_2;
BP  = Channel_3;

Fs = 1000;

t = (0:length(ECG)-1)/Fs;


figure;

subplot(3,1,1)
plot(t,PPG)
grid on
title('Raw PPG Signal')
xlabel('Time (s)')
ylabel('Amplitude')


subplot(3,1,2)
plot(t,ECG)
grid on
title('Raw ECG Signal')
xlabel('Time (s)')
ylabel('Amplitude')


subplot(3,1,3)
plot(t,BP)
grid on
title('Reference BP Signal')
xlabel('Time (s)')
ylabel('Amplitude')