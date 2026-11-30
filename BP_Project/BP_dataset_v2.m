%% BP_dataset_v2.m  -  corrected dataset builder (replaces BP_dataset_generation.m,
%  ECG_feature_extraction.m, PPG_feature_extraction.m and ECG_PPG_feature_fusion.m)
%
%  Fixes compared with the old scripts:
%   1. Channel order of the UCI "Cuff-Less Blood Pressure Estimation" data is
%        row 1 = PPG, row 2 = ABP (mmHg), row 3 = ECG
%      (checked on Part_1{1}: row 3 has sharp QRS spikes, row 1 is a smooth pulse,
%       row 2 is 50-160 mmHg). The old code used row 1 (PPG) as "ECG" and row 3
%      (ECG) as "PPG", and ECG_processing.m used row 2 (ABP) as "ECG".
%   2. Sampling rate is 125 Hz, not 1000 Hz. With Fs = 1000 every filter cutoff,
%      every MinPeakDistance (450 samples = 3.6 s!) and every time value was wrong
%      by a factor of 8.
%   3. Features and labels are computed in the SAME loop and saved on the SAME
%      row, so they can never be mis-aligned. (Before, ECG_PPG_feature_fusion
%      indexed BP_label_matrix (2986 rows) with positions from ECG_valid_index
%      (2711 rows) - labels belonged to different records.)
%   4. Sample indices (mean/max/min/std of R locations) are no longer used as
%      features - they only encode record length, not physiology.
%   5. Each record is cut into 30 s windows; record_id is saved so the training
%      script can keep all windows of one record on the same side of the split.
%
%   6. (2026-11-30, before the first run) PAT uses sub-sample timing of the R peak
%      and of the PPG upstroke (refine_peaks, the same parabola method as bp_core.py
%      in the prototype). At 125 Hz one sample is 8 ms = 4 mmHg SBP in the default
%      PAT model, so whole-sample timing would add noise. The start sample of each
%      window (win_start) is also saved, for the per-record calibration analysis.
%
%  Output: BP_dataset_v2.mat with X (features), Y = [SBP DBP MAP], record_id,
%          win_start, feature_names.  MATLAB R2018a compatible (Signal + Statistics).

clc; clear; close all;

load('Part_1.mat');                 % variable Part_1 : 1 x N cell, each 3 x L
Fs      = 125;
WIN_S   = 30;
win     = WIN_S * Fs;

feature_names = {'HR','RR_mean','RR_std','PAT_median','PAT_std', ...
                 'PPG_amp','PPG_rise_time','PPG_HR','inv_PAT'};

X = []; Y = []; record_id = []; win_start = [];

[b_qrs, a_qrs] = butter(3, [5 15]/(Fs/2), 'bandpass');
[b_ecg, a_ecg] = butter(3, [0.5 40]/(Fs/2), 'bandpass');
[b_ppg, a_ppg] = butter(3, [0.5 8]/(Fs/2), 'bandpass');

for k = 1:numel(Part_1)
    if mod(k,100) == 0, fprintf('record %d / %d\n', k, numel(Part_1)); end
    rec = Part_1{k};
    if size(rec,2) < win, continue; end

    for s = 1:win:(size(rec,2) - win + 1)
        seg = rec(:, s:s+win-1);
        PPG = seg(1,:);  ABP = seg(2,:);  ECG = seg(3,:);

        %% ---------- ECG R peaks (Pan-Tompkins style) ----------
        x    = ECG - median(ECG);
        qrs  = filtfilt(b_qrs, a_qrs, x);
        disp_ecg = filtfilt(b_ecg, a_ecg, x);
        env  = movmean(gradient(qrs).^2, round(0.15*Fs));
        thr  = median(env) + 0.3*(prctile(env,98) - median(env));
        [~, cand] = findpeaks(env, 'MinPeakHeight', thr, ...
                              'MinPeakDistance', round(0.30*Fs));
        if numel(cand) < 10, continue; end

        h = round(0.08*Fs);
        % polarity check
        posv = zeros(size(cand)); negv = posv;
        for i = 1:numel(cand)
            w = max(1,cand(i)-h):min(win,cand(i)+h);
            posv(i) = max(disp_ecg(w)); negv(i) = -min(disp_ecg(w));
        end
        if median(negv) > median(posv), disp_ecg = -disp_ecg; end

        R = zeros(size(cand));
        for i = 1:numel(cand)
            w = max(1,cand(i)-h):min(win,cand(i)+h);
            [~, j] = max(disp_ecg(w));
            R(i) = w(1) + j - 1;
        end
        R = unique(R);

        RR = diff(R)/Fs;
        RR = RR(RR > 0.33 & RR < 1.5);
        if numel(RR) < 5, continue; end
        RR = RR(abs(RR - median(RR)) < 0.25*median(RR));
        if numel(RR) < 5, continue; end

        %% ---------- PPG upstrokes and peaks ----------
        ppg   = filtfilt(b_ppg, a_ppg, PPG - mean(PPG));
        slope = gradient(ppg);
        [~, up] = findpeaks(slope, 'MinPeakHeight', prctile(slope,75), ...
                            'MinPeakDistance', round(0.33*Fs));
        [pk_val, pk] = findpeaks(ppg, 'MinPeakDistance', round(0.33*Fs), ...
                                 'MinPeakProminence', 0.3*std(ppg));
        [ft_val, ~]  = findpeaks(-ppg, 'MinPeakDistance', round(0.33*Fs));
        if numel(up) < 5 || numel(pk) < 5 || numel(ft_val) < 5, continue; end

        %% ---------- PAT: R peak -> next PPG upstroke ----------
        % beats are chosen with whole samples; the time difference uses sub-sample
        % positions (R apex on the displayed ECG, upstroke on the PPG slope)
        Rx  = refine_peaks(disp_ecg, R);
        upx = refine_peaks(slope, up);
        maxPAT = 0.9*median(RR);
        PAT = [];
        for i = 1:numel(R)
            j = find(up >= R(i) + round(0.10*Fs) & up <= R(i) + round(maxPAT*Fs), 1);
            if ~isempty(j), PAT(end+1) = (upx(j) - Rx(i))/Fs; end %#ok<AGROW>
        end
        if numel(PAT) < 5, continue; end
        PAT = PAT(abs(PAT - median(PAT)) < 0.06);
        if numel(PAT) < 5, continue; end

        % rise time: upstroke to following systolic peak
        rise = [];
        for i = 1:numel(up)
            p = pk(pk > up(i) & pk < up(i) + round(0.4*Fs));
            if ~isempty(p), rise(end+1) = (p(1) - up(i))/Fs; end %#ok<AGROW>
        end
        if isempty(rise), continue; end

        ppgRR = diff(pk)/Fs;
        ppgRR = ppgRR(ppgRR > 0.33 & ppgRR < 1.5);
        if isempty(ppgRR), continue; end

        %% ---------- ABP labels ----------
        [sbp, ~] = findpeaks(ABP,  'MinPeakDistance', round(0.33*Fs), 'MinPeakProminence', 10);
        [dbp, ~] = findpeaks(-ABP, 'MinPeakDistance', round(0.33*Fs), 'MinPeakProminence', 10);
        dbp = -dbp;
        if numel(sbp) < 5 || numel(dbp) < 5, continue; end
        SBP = median(sbp);  DBP = median(dbp);
        if SBP < 70 || SBP > 200 || DBP < 40 || DBP > 130 || SBP - DBP < 15, continue; end
        MAP = DBP + (SBP - DBP)/3;

        %% ---------- store (features and labels on the same row) ----------
        f = [60/mean(RR), mean(RR), std(RR), median(PAT), std(PAT), ...
             median(pk_val) + median(ft_val), median(rise), 60/mean(ppgRR), ...
             1/median(PAT)];
        X(end+1,:)      = f;                 %#ok<AGROW>
        Y(end+1,:)      = [SBP DBP MAP];     %#ok<AGROW>
        record_id(end+1,1) = k;              %#ok<AGROW>
        win_start(end+1,1) = s;              %#ok<AGROW>
    end
end

save('BP_dataset_v2.mat', 'X', 'Y', 'record_id', 'win_start', 'feature_names', 'Fs', 'WIN_S');
fprintf('Saved %d windows from %d records to BP_dataset_v2.mat\n', ...
        size(X,1), numel(unique(record_id)));


function out = refine_peaks(y, idx)
% Sub-sample position of each local maximum: parabola through the peak sample and its
% two neighbours, offset limited to +-0.5 sample (same as refine_peaks in bp_core.py).
out = double(idx);
for k = 1:numel(idx)
    i = idx(k);
    if i > 1 && i < numel(y)
        a = y(i-1); b = y(i); c = y(i+1);
        den = a - 2*b + c;
        if den < 0                      % a real maximum
            out(k) = i + max(-0.5, min(0.5, 0.5*(a - c)/den));
        end
    end
end
end
