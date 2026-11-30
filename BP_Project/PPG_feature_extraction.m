clc;
clear;
close all;


%% ==========================================
% PPG FEATURE EXTRACTION WITH VALID INDEX
% ==========================================


%% Load Dataset

load('Part_1.mat');

Fs = 1000;

num_records = length(Part_1);


%% Storage

PPG_feature_matrix = [];

PPG_valid_index = [];



%% Process all records

for k = 1:num_records

    fprintf('Processing PPG record %d/%d\n',...
        k,num_records);


    data = Part_1{k};


    ECG = data(1,:);

    PPG = data(3,:);



    %% ===============================
    % ECG R Peak Detection
    % ===============================


    [b,a] = butter(4,...
        [5 40]/(Fs/2),...
        'bandpass');


    ECG_filtered = filtfilt(b,a,ECG);


    ECG_abs = abs(ECG_filtered);


    smooth_ECG = movmean(ECG_abs,50);


    threshold = 0.45*max(smooth_ECG);


    [~,R_locs] = findpeaks(...
        smooth_ECG,...
        'MinPeakHeight',threshold,...
        'MinPeakDistance',450);



    %% ===============================
    % PPG Peak Detection
    % ===============================


    PPG_filtered = smoothdata(PPG,'movmean',50);


    [PPG_peaks,PPG_locs] = findpeaks(...
        PPG_filtered,...
        'MinPeakDistance',450,...
        'MinPeakProminence',0.1);



    if length(R_locs)<2 || length(PPG_locs)<2

        continue

    end



    %% ===============================
    % PAT Calculation
    % ===============================


    PAT = [];


    for i = 1:length(R_locs)


        next_ppg = PPG_locs(PPG_locs > R_locs(i));


        if ~isempty(next_ppg)


            delay = next_ppg(1)-R_locs(i);


            PAT(end+1)=delay/Fs;


        end

    end



    if isempty(PAT)

        continue

    end



    %% ===============================
    % PPG Features
    % ===============================


    features = [

        mean(PAT)
        std(PAT)
        min(PAT)
        max(PAT)

        mean(PPG_filtered)
        std(PPG_filtered)
        max(PPG_filtered)
        min(PPG_filtered)

    ];



    %% Store Features


    PPG_feature_matrix = [

        PPG_feature_matrix;
        features'

    ];


    % Store original record number

    PPG_valid_index(end+1)=k;


end



%% Save Results


save('PPG_features.mat',...
    'PPG_feature_matrix',...
    'PPG_valid_index');


disp('=================================')

disp('PPG feature extraction completed')

disp('=================================')


size(PPG_feature_matrix)

length(PPG_valid_index)