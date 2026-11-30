clc;
clear;
close all;


%% ==========================================
% ECG + PPG FUSION MODEL EVALUATION
% ==========================================


%% Load files

load('ECG_PPG_Fusion_Dataset.mat');

load('Fusion_BP_Model.mat');

load('Fusion_test_indices.mat');


disp('Fusion dataset and model loaded successfully');



%% Select unseen test samples

X_test = Fusion_features(test_index,:);

Y_test = BP_labels(test_index,:);



%% Normalize using training parameters

X_test_norm = (X_test - mu)./sigma;



%% Prediction

SBP_pred = predict(SBP_model,X_test_norm);

DBP_pred = predict(DBP_model,X_test_norm);

MAP_pred = predict(MAP_model,X_test_norm);



%% ==========================================
% Performance Metrics
% ==========================================


% SBP

SBP_MAE = mean(abs(SBP_pred - Y_test(:,1)));

SBP_RMSE = sqrt(mean((SBP_pred - Y_test(:,1)).^2));

SBP_R = corr(SBP_pred,Y_test(:,1));



% DBP

DBP_MAE = mean(abs(DBP_pred - Y_test(:,2)));

DBP_RMSE = sqrt(mean((DBP_pred - Y_test(:,2)).^2));

DBP_R = corr(DBP_pred,Y_test(:,2));



% MAP

MAP_MAE = mean(abs(MAP_pred - Y_test(:,3)));

MAP_RMSE = sqrt(mean((MAP_pred - Y_test(:,3)).^2));

MAP_R = corr(MAP_pred,Y_test(:,3));



%% Display Results

disp('=================================')

disp('FINAL ECG + PPG FUSION PERFORMANCE')

disp('=================================')


fprintf('SBP MAE  = %.2f mmHg\n',SBP_MAE);
fprintf('SBP RMSE = %.2f mmHg\n',SBP_RMSE);
fprintf('SBP R    = %.2f\n\n',SBP_R);



fprintf('DBP MAE  = %.2f mmHg\n',DBP_MAE);
fprintf('DBP RMSE = %.2f mmHg\n',DBP_RMSE);
fprintf('DBP R    = %.2f\n\n',DBP_R);



fprintf('MAP MAE  = %.2f mmHg\n',MAP_MAE);
fprintf('MAP RMSE = %.2f mmHg\n',MAP_RMSE);
fprintf('MAP R    = %.2f\n',MAP_R);



%% ==========================================
% Plot Results
% ==========================================


figure;

plot(Y_test(:,1),'b','LineWidth',1.5);
hold on;
plot(SBP_pred,'r','LineWidth',1.5);

grid on;

title('ECG + PPG Fusion: SBP Prediction');

xlabel('Test Samples');

ylabel('SBP (mmHg)');

legend('Actual SBP','Predicted SBP');



figure;

plot(Y_test(:,2),'b','LineWidth',1.5);
hold on;
plot(DBP_pred,'r','LineWidth',1.5);

grid on;

title('ECG + PPG Fusion: DBP Prediction');

xlabel('Test Samples');

ylabel('DBP (mmHg)');

legend('Actual DBP','Predicted DBP');



figure;

plot(Y_test(:,3),'b','LineWidth',1.5);
hold on;
plot(MAP_pred,'r','LineWidth',1.5);

grid on;

title('ECG + PPG Fusion: MAP Prediction');

xlabel('Test Samples');

ylabel('MAP (mmHg)');

legend('Actual MAP','Predicted MAP');



%% Save Results

save('Fusion_Model_Performance.mat',...
    'SBP_MAE','SBP_RMSE','SBP_R',...
    'DBP_MAE','DBP_RMSE','DBP_R',...
    'MAP_MAE','MAP_RMSE','MAP_R');



disp('Fusion model performance saved successfully');