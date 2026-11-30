clc;
clear;
close all;


%% Load trained BP model

load('Final_BP_Model.mat');

disp('Final BP model loaded successfully');


%% Load ECG features

load('ECG_features.mat');

disp('ECG features loaded successfully');



%% Prepare ECG feature vector
% Same features used during training

X_test = [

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

X_test = X_test';



%% Normalize using training parameters

X_test_norm = (X_test - mu)./sigma;



%% BP Prediction

Predicted_SBP = predict(SBP_model,X_test_norm);

Predicted_DBP = predict(DBP_model,X_test_norm);

Predicted_MAP = predict(MAP_model,X_test_norm);



%% Display Result

disp('=============================')

disp('Predicted Blood Pressure')

disp('=============================')


fprintf('Predicted SBP = %.2f mmHg\n',...
    Predicted_SBP);


fprintf('Predicted DBP = %.2f mmHg\n',...
    Predicted_DBP);


fprintf('Predicted MAP = %.2f mmHg\n',...
    Predicted_MAP);
