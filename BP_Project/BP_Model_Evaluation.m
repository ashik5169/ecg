clc;
clear;
close all;


%% ==========================================
% BP MODEL EVALUATION
% ==========================================


%% Load Dataset

load('BP_training_dataset.mat');

disp('Dataset loaded successfully');


%% Load Final Model

load('Final_BP_Model.mat');

disp('Final BP model loaded successfully');



%% Prepare Data

X = ECG_feature_matrix;

Y = BP_label_matrix;



%% Normalize Features

X_norm = (X - mu)./sigma;



%% Prediction

SBP_prediction = predict(SBP_model,X_norm);

DBP_prediction = predict(DBP_model,X_norm);

MAP_prediction = predict(MAP_model,X_norm);



%% ==========================================
% Calculate Performance Metrics
% ==========================================


% SBP

SBP_MAE = mean(abs(SBP_prediction - Y(:,1)));

SBP_RMSE = sqrt(mean((SBP_prediction - Y(:,1)).^2));

SBP_R = corr(SBP_prediction,Y(:,1));


% DBP

DBP_MAE = mean(abs(DBP_prediction - Y(:,2)));

DBP_RMSE = sqrt(mean((DBP_prediction - Y(:,2)).^2));

DBP_R = corr(DBP_prediction,Y(:,2));


% MAP

MAP_MAE = mean(abs(MAP_prediction - Y(:,3)));

MAP_RMSE = sqrt(mean((MAP_prediction - Y(:,3)).^2));

MAP_R = corr(MAP_prediction,Y(:,3));



%% Display Results

disp('=================================')
disp('BP Model Performance')
disp('=================================')


fprintf('SBP MAE = %.2f mmHg\n',SBP_MAE);
fprintf('SBP RMSE = %.2f mmHg\n',SBP_RMSE);
fprintf('SBP Correlation = %.2f\n\n',SBP_R);


fprintf('DBP MAE = %.2f mmHg\n',DBP_MAE);
fprintf('DBP RMSE = %.2f mmHg\n',DBP_RMSE);
fprintf('DBP Correlation = %.2f\n\n',DBP_R);


fprintf('MAP MAE = %.2f mmHg\n',MAP_MAE);
fprintf('MAP RMSE = %.2f mmHg\n',MAP_RMSE);
fprintf('MAP Correlation = %.2f\n',MAP_R);



%% ==========================================
% Plot Results
% ==========================================


figure;

plot(Y(:,1),'b','LineWidth',1.5);

hold on;

plot(SBP_prediction,'r','LineWidth',1.5);

grid on;

title('SBP Prediction');

xlabel('Sample');

ylabel('SBP (mmHg)');

legend('Actual SBP','Predicted SBP');



figure;

plot(Y(:,2),'b','LineWidth',1.5);

hold on;

plot(DBP_prediction,'r','LineWidth',1.5);

grid on;

title('DBP Prediction');

xlabel('Sample');

ylabel('DBP (mmHg)');

legend('Actual DBP','Predicted DBP');



figure;

plot(Y(:,3),'b','LineWidth',1.5);

hold on;

plot(MAP_prediction,'r','LineWidth',1.5);

grid on;

title('MAP Prediction');

xlabel('Sample');

ylabel('MAP (mmHg)');

legend('Actual MAP','Predicted MAP');



%% Save Results

save('BP_Model_Performance.mat',...
    'SBP_MAE',...
    'SBP_RMSE',...
    'SBP_R',...
    'DBP_MAE',...
    'DBP_RMSE',...
    'DBP_R',...
    'MAP_MAE',...
    'MAP_RMSE',...
    'MAP_R');



disp('Performance results saved successfully');
