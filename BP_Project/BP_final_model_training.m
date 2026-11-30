clc;
clear;
close all;


%% ==========================================
% FINAL BP MODEL TRAINING
% ==========================================


%% Load Dataset

load('BP_training_dataset.mat');

disp('BP training dataset loaded successfully');


%% Separate Input and Output

X = ECG_feature_matrix;

Y = BP_label_matrix;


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

random_index = randperm(N);


train_size = round(0.8*N);


train_idx = random_index(1:train_size);

test_idx = random_index(train_size+1:end);



X_train = X_norm(train_idx,:);

Y_train = Y(train_idx,:);


X_test = X_norm(test_idx,:);

Y_test = Y(test_idx,:);



% Save test index for final evaluation

save('test_indices.mat','test_idx');


disp('Training and testing data prepared');



%% ==========================================
% Train Regression Models
% ==========================================


SBP_model = fitrensemble(...
    X_train,...
    Y_train(:,1),...
    'Method','Bag');


DBP_model = fitrensemble(...
    X_train,...
    Y_train(:,2),...
    'Method','Bag');


MAP_model = fitrensemble(...
    X_train,...
    Y_train(:,3),...
    'Method','Bag');



disp('BP regression models trained successfully');



%% ==========================================
% Quick Test Prediction
% ==========================================


SBP_test_prediction = predict(SBP_model,X_test);

DBP_test_prediction = predict(DBP_model,X_test);

MAP_test_prediction = predict(MAP_model,X_test);



%% Calculate Test RMSE


SBP_RMSE = sqrt(mean((SBP_test_prediction-Y_test(:,1)).^2));

DBP_RMSE = sqrt(mean((DBP_test_prediction-Y_test(:,2)).^2));

MAP_RMSE = sqrt(mean((MAP_test_prediction-Y_test(:,3)).^2));



disp('===============================')

disp('Initial Test Performance')

disp('===============================')


fprintf('SBP RMSE = %.2f mmHg\n',SBP_RMSE);

fprintf('DBP RMSE = %.2f mmHg\n',DBP_RMSE);

fprintf('MAP RMSE = %.2f mmHg\n',MAP_RMSE);



%% ==========================================
% Save Final Model
% ==========================================


save('Final_BP_Model.mat',...
    'SBP_model',...
    'DBP_model',...
    'MAP_model',...
    'mu',...
    'sigma');



disp('=================================')

disp('Final BP Model saved successfully')

disp('=================================')
