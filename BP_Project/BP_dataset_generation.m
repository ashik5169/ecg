clc;
clear;
close all;


%% ==========================================
% Generate BP Training Dataset
% ==========================================


load('Part_1.mat');

disp('Dataset loaded');


Fs = 1000;

num_records = length(Part_1);


%% Storage

ECG_feature_matrix = [];

BP_label_matrix = [];



%% ==========================================
% Process all records
% ==========================================

for k = 1:num_records


    fprintf('Processing record %d / %d\n',...
        k,num_records);


    data = Part_1{k};


    % Channels

    ECG = data(1,:);

    ABP = data(2,:);



    %% ECG processing

    [b,a] = butter(4,...
        [5 40]/(Fs/2),...
        'bandpass');


    ECG_filtered = filtfilt(b,a,ECG);



    ECG_abs = abs(ECG_filtered);

    smooth_ECG = movmean(ECG_abs,50);


    threshold = 0.45*max(smooth_ECG);


    [~,locs] = findpeaks(...
        smooth_ECG,...
        'MinPeakHeight',threshold,...
        'MinPeakDistance',450);



    if length(locs)<2
        continue
    end



    RR = diff(locs)/Fs;


    HR = 60/mean(RR);



    ECG_features = [

        HR;
        mean(RR);
        min(RR);
        max(RR);
        std(RR);
        mean(locs);
        max(locs);
        min(locs);
        std(locs)

    ];


    %% ABP processing


    [SBP_peaks,~] = findpeaks(ABP,...
        'MinPeakDistance',400,...
        'MinPeakProminence',10);



    [DBP_points,~] = findpeaks(-ABP,...
        'MinPeakDistance',400,...
        'MinPeakProminence',5);



    DBP_points = -DBP_points;



    if isempty(SBP_peaks) || isempty(DBP_points)

        continue

    end



    SBP = mean(SBP_peaks);

    DBP = mean(DBP_points);

    MAP = DBP+(SBP-DBP)/3;



    %% Store


    ECG_feature_matrix = [
        ECG_feature_matrix;
        ECG_features'
    ];


    BP_label_matrix = [
        BP_label_matrix;
        SBP DBP MAP
    ];


end



%% Save dataset


save('BP_training_dataset.mat',...
    'ECG_feature_matrix',...
    'BP_label_matrix');


disp('================================')
disp('BP dataset generation completed')
disp('================================')


size(ECG_feature_matrix)

size(BP_label_matrix)