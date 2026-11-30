clc;
clear;
close all;


%% ==========================================
% ECG FEATURE EXTRACTION WITH VALID INDEX
% ==========================================


%% Load ECG data

load('Part_1.mat');

Fs = 1000;

num_records = length(Part_1);



%% Storage

ECG_feature_matrix = [];

ECG_valid_index = [];



%% Process all records

for k = 1:num_records

    fprintf('Processing ECG record %d/%d\n',...
        k,num_records);


    data = Part_1{k};


    % ECG channel

    ECG = data(1,:);



    %% ===============================
    % ECG Filtering
    % ===============================

    [b,a] = butter(4,...
        [5 40]/(Fs/2),...
        'bandpass');


    ECG_filtered = filtfilt(b,a,ECG);



    %% ===============================
    % R Peak Detection
    % ===============================

    ECG_abs = abs(ECG_filtered);


    smooth_ECG = movmean(ECG_abs,50);


    threshold = 0.45*max(smooth_ECG);


    [~,R_locs] = findpeaks(...
        smooth_ECG,...
        'MinPeakHeight',threshold,...
        'MinPeakDistance',450);



    % Skip poor signals

    if length(R_locs)<3

        continue

    end



    %% ===============================
    % ECG Features
    % ===============================


    RR = diff(R_locs)/Fs;


    HeartRate = 60/mean(RR);



    features = [

        HeartRate;

        mean(RR);

        min(RR);

        max(RR);

        std(RR);

        mean(R_locs);

        max(R_locs);

        min(R_locs);

        std(R_locs)

    ];



    %% Store features


    ECG_feature_matrix = [

        ECG_feature_matrix;

        features'

    ];


    % Save original record number

    ECG_valid_index(end+1)=k;


end



%% Save ECG features


save('ECG_features.mat',...
    'ECG_feature_matrix',...
    'ECG_valid_index');


disp('=================================')

disp('ECG feature extraction completed')

disp('=================================')



size(ECG_feature_matrix)

length(ECG_valid_index)
