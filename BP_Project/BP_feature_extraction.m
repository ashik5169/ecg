clc;
clear;
close all;


%% Load ECG and PPG data

load('ECG_features.mat');

load('PPG_features.mat');

load('BP_training_dataset.mat');


disp('Feature files loaded');


%% Find common records

[common_index, ECG_pos, PPG_pos] = intersect(...
    ECG_valid_index,...
    PPG_valid_index);


disp('Matching records found:')

length(common_index)



%% Select matching features

ECG_features = ECG_feature_matrix(ECG_pos,:);

PPG_features = PPG_feature_matrix(PPG_pos,:);

BP_labels = BP_label_matrix(ECG_pos,:);



%% Combine ECG + PPG

Fusion_features = [

    ECG_features ...
    PPG_features

];


%% Check sizes

disp('Fusion feature size')

size(Fusion_features)


disp('BP label size')

size(BP_labels)



%% Save

save('ECG_PPG_Fusion_Dataset.mat',...
    'Fusion_features',...
    'BP_labels');


disp('ECG + PPG fusion dataset saved successfully');