%% BP_model_training_v2.m  -  honest training / evaluation on BP_dataset_v2.mat
%
%  Fixes compared with the old training scripts:
%   - Split by RECORD, not by row: windows from one record never appear in both
%     training and test sets (otherwise the model memorises the record).
%   - Normalisation (mu, sigma) comes from the training set only.
%   - Reports a "predict the training mean" baseline. A model is only useful
%     if it clearly beats this baseline.
%   - Reports mean error +/- SD, the form used by the AAMI standard
%     (requirement: |mean| <= 5 mmHg and SD <= 8 mmHg).
%  Note: UCI records do not carry patient IDs, so different records may still
%  come from the same patient. Treat results as optimistic.

clc; clear; close all;
load('BP_dataset_v2.mat');
% (2026-11-30) scatter plots are also saved as PNG files, so the script can run
% without a screen (e.g. matlab -r) and the figures can go into the report
outdir = fullfile('analysis', 'results');
if ~exist(outdir, 'dir'), mkdir(outdir); end

ok = all(isfinite(X),2) & all(isfinite(Y),2);
X = X(ok,:);  Y = Y(ok,:);  record_id = record_id(ok);

rng(1);
recs  = unique(record_id);
recs  = recs(randperm(numel(recs)));
nTest = round(0.2*numel(recs));
testRec = recs(1:nTest);
isTest  = ismember(record_id, testRec);

Xtr = X(~isTest,:);  Ytr = Y(~isTest,:);
Xte = X(isTest,:);   Yte = Y(isTest,:);

mu = mean(Xtr);  sigma = std(Xtr);  sigma(sigma == 0) = 1;
Xtr_n = (Xtr - mu)./sigma;
Xte_n = (Xte - mu)./sigma;

names = {'SBP','DBP','MAP'};
models = cell(1,3);
fprintf('Train windows %d (%d records), test windows %d (%d records)\n\n', ...
        size(Xtr,1), numel(recs)-nTest, size(Xte,1), nTest);

for j = 1:3
    models{j} = fitrensemble(Xtr_n, Ytr(:,j), 'Method', 'Bag', 'NumLearningCycles', 100);
    pred = predict(models{j}, Xte_n);
    err  = pred - Yte(:,j);
    base = mean(Ytr(:,j)) - Yte(:,j);
    fprintf('%s: MAE %.2f  RMSE %.2f  R %.2f  mean err %.2f +/- %.2f mmHg | baseline MAE %.2f\n', ...
            names{j}, mean(abs(err)), sqrt(mean(err.^2)), corr(pred, Yte(:,j)), ...
            mean(err), std(err), mean(abs(base)));

    figure; scatter(Yte(:,j), pred, 8, 'filled'); hold on;
    lim = [min(Yte(:,j)) max(Yte(:,j))]; plot(lim, lim, 'r--');
    xlabel(['Reference ' names{j} ' (mmHg)']); ylabel(['Predicted ' names{j} ' (mmHg)']);
    title([names{j} ' - unseen records']); grid on;
    saveas(gcf, fullfile(outdir, ['BP_v2_' names{j} '_unseen_records.png']));
end

SBP_model = models{1}; DBP_model = models{2}; MAP_model = models{3};
save('BP_model_v2.mat', 'SBP_model', 'DBP_model', 'MAP_model', 'mu', 'sigma', ...
     'feature_names', 'testRec');
disp('Saved BP_model_v2.mat');
