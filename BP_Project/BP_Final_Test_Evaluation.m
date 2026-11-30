clc;
clear;
close all;


%% Load files

load('BP_training_dataset.mat');
load('Final_BP_Model.mat');
load('test_indices.mat');


disp('Files loaded successfully');


%% Select only unseen test samples

X_test = ECG_feature_matrix(test_idx,:);

Y_test = BP_label_matrix(test_idx,:);



%% Normalize

X_test_norm = (X_test - mu)./sigma;



%% Predict

SBP_pred = predict(SBP_model,X_test_norm);

DBP_pred = predict(DBP_model,X_test_norm);

MAP_pred = predict(MAP_model,X_test_norm);



%% Metrics


SBP_MAE = mean(abs(SBP_pred-Y_test(:,1)));
SBP_RMSE = sqrt(mean((SBP_pred-Y_test(:,1)).^2));
SBP_R = corr(SBP_pred,Y_test(:,1));


DBP_MAE = mean(abs(DBP_pred-Y_test(:,2)));
DBP_RMSE = sqrt(mean((DBP_pred-Y_test(:,2)).^2));
DBP_R = corr(DBP_pred,Y_test(:,2));


MAP_MAE = mean(abs(MAP_pred-Y_test(:,3)));
MAP_RMSE = sqrt(mean((MAP_pred-Y_test(:,3)).^2));
MAP_R = corr(MAP_pred,Y_test(:,3));



%% Display

disp('==============================')
disp('FINAL TEST PERFORMANCE')
disp('==============================')


fprintf('SBP MAE  = %.2f mmHg\n',SBP_MAE);
fprintf('SBP RMSE = %.2f mmHg\n',SBP_RMSE);
fprintf('SBP R    = %.2f\n\n',SBP_R);


fprintf('DBP MAE  = %.2f mmHg\n',DBP_MAE);
fprintf('DBP RMSE = %.2f mmHg\n',DBP_RMSE);
fprintf('DBP R    = %.2f\n\n',DBP_R);


fprintf('MAP MAE  = %.2f mmHg\n',MAP_MAE);
fprintf('MAP RMSE = %.2f mmHg\n',MAP_RMSE);
fprintf('MAP R    = %.2f\n',MAP_R);



%% Save final result

save('Final_Test_Performance.mat',...
'SBP_MAE','SBP_RMSE','SBP_R',...
'DBP_MAE','DBP_RMSE','DBP_R',...
'MAP_MAE','MAP_RMSE','MAP_R');


disp('Final test performance saved');
