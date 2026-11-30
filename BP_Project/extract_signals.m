clc;
clear;
close all;

%% ===============================
%  LOAD DATASET
% ================================

load('Part_1.mat');

disp('Dataset loaded successfully');

% Check dataset size
disp('Dataset structure:');
disp(size(Part_1));


%% ===============================
%  SELECT FIRST RECORD
% ================================

signal = Part_1{1};

disp('Selected first record');
disp('Signal size:');
disp(size(signal));


% Separate channels

Channel_1 = signal(1,:);
Channel_2 = signal(2,:);
Channel_3 = signal(3,:);


%% ===============================
%  PLOT COMPLETE SIGNALS
% ================================

figure('Name','Complete Raw Signals');

subplot(3,1,1)
plot(Channel_1)
grid on
title('Channel 1 - Complete Signal')


subplot(3,1,2)
plot(Channel_2)
grid on
title('Channel 2 - Complete Signal')


subplot(3,1,3)
plot(Channel_3)
grid on
title('Channel 3 - Complete Signal')



%% ===============================
%  ZOOMED SIGNAL VIEW
% ================================

% Sampling frequency assumption
Fs = 1000;   

% First 10 seconds
samples = 1:(10*Fs);


figure('Name','First 10 Seconds');

subplot(3,1,1)
plot(samples/Fs, Channel_1(samples))
grid on
xlabel('Time (seconds)')
ylabel('Amplitude')
title('Channel 1 - First 10 Seconds')


subplot(3,1,2)
plot(samples/Fs, Channel_2(samples))
grid on
xlabel('Time (seconds)')
ylabel('Amplitude')
title('Channel 2 - First 10 Seconds')


subplot(3,1,3)
plot(samples/Fs, Channel_3(samples))
grid on
xlabel('Time (seconds)')
ylabel('Amplitude')
title('Channel 3 - First 10 Seconds')



%% ===============================
%  SAVE EXTRACTED SIGNALS
% ================================

save('extracted_signals.mat', ...
    'Channel_1', ...
    'Channel_2', ...
    'Channel_3', ...
    'Fs');


disp('Extraction completed successfully');
disp('Saved file: extracted_signals.mat');