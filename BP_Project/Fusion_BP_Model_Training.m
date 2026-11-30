clc;
clear;
close all;


%% ==========================================
% ECG + PPG FUSION BP MODEL TRAINING
% ==========================================


%% Load Fusion Dataset

load('ECG_PPG_Fusion_Dataset.mat');

disp('ECG + PPG fusion dataset loaded successfully');


%% Input and Output

X = Fusion_features;

Y = BP_labels;



%% Remove invalid data

valid_index = all(~isnan(X),2) & all(~isnan(Y),2);

X = X(valid_index,:);

Y = Y(valid_index,:);



%% Normalize Features

mu = mean(X);

sigma = std(X);

X_norm = (X - mu)./sigma;



%% Train-Test Split

rng(1);

N = size(X_norm,1);

index = randperm(N);


train_size = round(0.8*N);


train_index = index(1:train_size);

test_index = index(train_size+1:end);



X_train = X_norm(train_index,:);

Y_train = Y(train_index,:);


X_test = X_norm(test_index,:);

Y_test = Y(test_index,:);



% Save test index for final evaluation

save('Fusion_test_indices.mat','test_index');



disp('Training and testing data prepared');



%% ==========================================
% Train Models
% ==========================================


% SBP model

SBP_model = fitrensemble(...
    X_train,...
    Y_train(:,1),...
    'Method','Bag');



% DBP model

DBP_model = fitrensemble(...
    X_train,...
    Y_train(:,2),...
    'Method','Bag');



% MAP model

MAP_model = fitrensemble(...
    X_train,...
    Y_train(:,3),...
    'Method','Bag');



disp('ECG + PPG BP models trained successfully');



%% ==========================================
% Quick Test
% ==========================================


SBP_prediction = predict(SBP_model,X_test);

DBP_prediction = predict(DBP_model,X_test);

MAP_prediction = predict(MAP_model,X_test);



SBP_RMSE = sqrt(mean((SBP_prediction-Y_test(:,1)).^2));

DBP_RMSE = sqrt(mean((DBP_prediction-Y_test(:,2)).^2));

MAP_RMSE = sqrt(mean((MAP_prediction-Y_test(:,3)).^2));



disp('===============================')

disp('Fusion Model Initial Performance')

disp('===============================')


fprintf('SBP RMSE = %.2f mmHg\n',SBP_RMSE);

fprintf('DBP RMSE = %.2f mmHg\n',DBP_RMSE);

fprintf('MAP RMSE = %.2f mmHg\n',MAP_RMSE);



%% Save Final Fusion Model


save('Fusion_BP_Model.mat',...
    'SBP_model',...
    'DBP_model',...
    'MAP_model',...
    'mu',...
    'sigma');


disp('================================')

disp('Fusion BP Model saved successfully')

disp('================================')