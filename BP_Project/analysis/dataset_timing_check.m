%% dataset_timing_check.m - is the long PAT in the UCI data physiological or a device delay?
%
% Why: in BP_dataset_v2.mat the ECG-to-PPG time (PAT) is ~0.5 s, about twice the
% fingertip PAT of the prototype (~0.24 s) and of typical published values.
%
% How: for every 10th record (300 records) and each 30 s window, the median time from
% the ECG R peak to the steepest upstroke of
%   (a) the arterial blood pressure (ABP, invasive line, usually the radial artery) and
%   (b) the fingertip PPG.
% Both pulses come from the same heartbeat, and the fingertip is only slightly further
% from the heart than the wrist, so physiologically the PPG upstroke should come a few
% tens of ms AFTER the ABP upstroke. A much larger gap means a signal delay inside the
% hospital monitor (it is then constant for a record and cancels out after calibration).
% Note: each upstroke is matched as the first one >= 50 ms after the R peak, so a delay
% longer than one beat would show up as (delay - RR).
%
% Run from BP_Project (needs Part_1.mat):  run('analysis/dataset_timing_check.m')
% Output: analysis/results/dataset_timing_check.csv and a printed summary.

clc; clear; close all;
% paths relative to this file (run() switches into the script's own folder)
here  = fileparts(mfilename('fullpath'));
if isempty(here), here = fullfile(pwd, 'analysis'); end
bpdir = fileparts(here);
m  = matfile(fullfile(bpdir, 'Part_1.mat'));
Fs = 125;  win = 30*Fs;
[b_qrs, a_qrs] = butter(3, [5 15]/(Fs/2), 'bandpass');
[b_ecg, a_ecg] = butter(3, [0.5 40]/(Fs/2), 'bandpass');
[b_pls, a_pls] = butter(3, [0.5 8]/(Fs/2), 'bandpass');

out = [];   % record, window start, RR (s), R->ABP (s), R->PPG (s)
for k = 1:10:3000
    rec = m.Part_1(1, k);  rec = rec{1};
    if size(rec, 2) < win, continue; end
    for s = 1:win:(size(rec, 2) - win + 1)
        seg = rec(:, s:s+win-1);
        [R, RR] = r_peaks(seg(3, :), Fs, b_qrs, a_qrs, b_ecg, a_ecg);
        if numel(R) < 10, continue; end
        abp = filtfilt(b_pls, a_pls, seg(2, :) - mean(seg(2, :)));
        ppg = filtfilt(b_pls, a_pls, seg(1, :) - mean(seg(1, :)));
        tA = delays(R, gradient(abp), Fs, RR);
        tP = delays(R, gradient(ppg), Fs, RR);
        if numel(tA) < 5 || numel(tP) < 5, continue; end
        out(end+1, :) = [k, s, RR, median(tA), median(tP)]; %#ok<AGROW>
    end
end

outdir = fullfile(here, 'results');
if ~exist(outdir, 'dir'), mkdir(outdir); end
T = array2table(out, 'VariableNames', {'record', 'win_start', 'RR_s', 'R_to_ABP_s', 'R_to_PPG_s'});
writetable(T, fullfile(outdir, 'dataset_timing_check.csv'));

gap = out(:, 5) - out(:, 4);
fprintf('Windows: %d from %d records\n', size(out, 1), numel(unique(out(:, 1))));
fprintf('RR            median %4.0f ms\n', 1000*median(out(:, 3)));
fprintf('R -> ABP      median %4.0f ms  (5-95%%: %.0f-%.0f)\n', 1000*median(out(:, 4)), ...
        1000*prctile(out(:, 4), 5), 1000*prctile(out(:, 4), 95));
fprintf('R -> PPG      median %4.0f ms  (5-95%%: %.0f-%.0f)\n', 1000*median(out(:, 5)), ...
        1000*prctile(out(:, 5), 5), 1000*prctile(out(:, 5), 95));
fprintf('PPG - ABP     median %4.0f ms  (5-95%%: %.0f-%.0f)\n', 1000*median(gap), ...
        1000*prctile(gap, 5), 1000*prctile(gap, 95));
fprintf('Share of windows where the PPG upstroke comes > 100 ms after the ABP upstroke: %.0f%%\n', ...
        100*mean(gap > 0.1));


function [R, RRmed] = r_peaks(ECG, Fs, b_qrs, a_qrs, b_ecg, a_ecg)
% Same R-peak method as BP_dataset_v2.m / bp_core.py
win  = numel(ECG);
x    = ECG - median(ECG);
qrs  = filtfilt(b_qrs, a_qrs, x);
disp_ecg = filtfilt(b_ecg, a_ecg, x);
env  = movmean(gradient(qrs).^2, round(0.15*Fs));
thr  = median(env) + 0.3*(prctile(env, 98) - median(env));
[~, cand] = findpeaks(env, 'MinPeakHeight', thr, 'MinPeakDistance', round(0.30*Fs));
R = []; RRmed = NaN;
if numel(cand) < 10, return; end
h = round(0.08*Fs);
posv = zeros(size(cand)); negv = posv;
for i = 1:numel(cand)
    w = max(1, cand(i)-h):min(win, cand(i)+h);
    posv(i) = max(disp_ecg(w)); negv(i) = -min(disp_ecg(w));
end
if median(negv) > median(posv), disp_ecg = -disp_ecg; end
R = zeros(size(cand));
for i = 1:numel(cand)
    w = max(1, cand(i)-h):min(win, cand(i)+h);
    [~, j] = max(disp_ecg(w));
    R(i) = w(1) + j - 1;
end
R = unique(R);
RR = diff(R)/Fs;
RR = RR(RR > 0.33 & RR < 1.5);
if numel(RR) < 5, R = []; return; end
RRmed = median(RR);
end


function t = delays(R, slope, Fs, RR)
% Time from each R peak to the first steep upstroke 50 ms ... 0.95 RR later
[~, up] = findpeaks(slope, 'MinPeakHeight', prctile(slope, 75), ...
                    'MinPeakDistance', round(0.33*Fs));
t = [];
for i = 1:numel(R)
    j = find(up >= R(i) + round(0.05*Fs) & up <= R(i) + round(0.95*RR*Fs), 1);
    if ~isempty(j), t(end+1) = (up(j) - R(i))/Fs; end %#ok<AGROW>
end
end
