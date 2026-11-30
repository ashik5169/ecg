clc;
clear;
close all;


%% ==========================================
% BP MODEL TRAINING
% MATLAB R2018a Compatible
% ==========================================


%% Load ECG Features

load('ECG_features.mat');

disp('ECG features loaded successfully');


%% Load BP Labels

load('BP_labels.mat');

disp('BP labels loaded successfully');



%% ==========================================
% Prepare ECG Input Features
% ==========================================

% Available ECG variables:
% HeartRate
% RR
% R_peaks
% R_peak_time
% ECG_filtered


X = [
    HeartRate;
    mean(RR);
    min(RR);
    max(RR);
    std(RR);
    mean(R_peaks);
    max(R_peaks);
    min(R_peaks);
    std(R_peaks)
];


% Convert to row vector

X = X';



%% ==========================================
% Prepare BP Target Values
% ==========================================

Target_SBP = SBP;

Target_DBP = DBP;

Target_MAP = MAP;


Y = [
    Target_SBP Target_DBP Target_MAP
];



%% ==========================================
% Normalize ECG Features
% ==========================================

[X_norm,X_settings] = mapminmax(X');

X_norm = X_norm';



%% ==========================================
% Train Regression Models
% ==========================================


% SBP Model

SBP_model = fitrsvm(...
    X_norm,...
    Y(:,1),...
    'KernelFunction','gaussian',...
    'Standardize',true);



% DBP Model

DBP_model = fitrsvm(...
    X_norm,...
    Y(:,2),...
    'KernelFunction','gaussian',...
    'Standardize',true);



% MAP Model

MAP_model = fitrsvm(...
    X_norm,...
    Y(:,3),...
    'KernelFunction','gaussian',...
    'Standardize',true);



disp('BP regression models trained successfully');



%% ==========================================
% Prediction Test
% ==========================================


SBP_prediction = predict(SBP_model,X_norm);

DBP_prediction = predict(DBP_model,X_norm);

MAP_prediction = predict(MAP_model,X_norm);



disp('=================================')

disp('Predicted BP Values')

disp('=================================')


fprintf('Predicted SBP = %.2f mmHg\n',...
    SBP_prediction);


fprintf('Predicted DBP = %.2f mmHg\n',...
    DBP_prediction);


fprintf('Predicted MAP = %.2f mmHg\n',...
    MAP_prediction);



disp('=================================')

disp('Actual BP Values')

disp('=================================')


fprintf('Actual SBP = %.2f mmHg\n',...
    Target_SBP);


fprintf('Actual DBP = %.2f mmHg\n',...
    Target_DBP);


fprintf('Actual MAP = %.2f mmHg\n',...
    Target_MAP);



%% ==========================================
% Save Model
% ==========================================


save('BP_model.mat',...
    'SBP_model',...
    'DBP_model',...
    'MAP_model',...
    'X_settings');


disp('BP model saved successfully');