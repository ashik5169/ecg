clc;
clear;
close all;

%% Load extracted ECG signal

load('extracted_signals.mat');

Fs = 1000;

ECG = Channel_2;

ECG = ECG(:)';


%% Time vector

t = (0:length(ECG)-1)/Fs;


%% Bandpass filter (5-40 Hz)

low_cutoff = 5;
high_cutoff = 40;

[b,a] = butter(4,...
    [low_cutoff high_cutoff]/(Fs/2),...
    'bandpass');

ECG_filtered = filtfilt(b,a,ECG);


% Remove DC component

ECG_filtered = ECG_filtered - mean(ECG_filtered);



%% Filtered ECG plot

figure;

plot(t,ECG_filtered);

grid on;

title('Filtered ECG Signal');

xlabel('Time (s)');
ylabel('Amplitude');



%% ===============================
% R PEAK DETECTION
% ===============================


ECG_abs = abs(ECG_filtered);


% Smooth ECG envelope

smooth_ECG = movmean(ECG_abs,50);


% Final threshold

threshold = 0.45*max(smooth_ECG);



% Detect candidate peaks

[candidate_peaks,candidate_locs] = findpeaks(...
    smooth_ECG,...
    'MinPeakHeight',threshold,...
    'MinPeakDistance',450);



%% Refine R peak locations

search_window = 80;

R_peaks = zeros(size(candidate_locs));


for i = 1:length(candidate_locs)

    start_point = max(candidate_locs(i)-search_window,1);

    end_point = min(candidate_locs(i)+search_window,...
                    length(ECG_filtered));


    segment = ECG_filtered(start_point:end_point);


    [~,index] = max(segment);


    R_peaks(i)=start_point+index-1;

end



%% Remove invalid and duplicate peaks

R_peaks = unique(R_peaks);


% Remove peaks closer than physiological RR distance

min_RR_samples = 450;


valid_peaks = [];


for i = 1:length(R_peaks)

    if isempty(valid_peaks)

        valid_peaks = R_peaks(i);

    elseif (R_peaks(i)-valid_peaks(end)) > min_RR_samples

        valid_peaks(end+1)=R_peaks(i);

    end

end


R_peaks = valid_peaks;



%% R peak time

R_peak_time = R_peaks/Fs;



%% Heart rate calculation

if length(R_peak_time)>1

    RR = diff(R_peak_time);

    HeartRate = 60/mean(RR);

else

    RR = [];

    HeartRate = NaN;

end


disp('Estimated Heart Rate:')
disp(HeartRate)


disp('Number of detected R peaks:')
disp(length(R_peaks))



%% Full ECG R peak plot


figure;

plot(t,ECG_filtered);

hold on;


plot(R_peak_time,...
     ECG_filtered(R_peaks),...
     'ro',...
     'MarkerSize',8,...
     'LineWidth',1.5);


grid on;


title('Final ECG R Peak Detection');


xlabel('Time (s)');

ylabel('Amplitude');


legend('Filtered ECG','R Peaks');



%% Zoomed ECG plot


figure;


plot(t,ECG_filtered);


hold on;


plot(R_peak_time,...
     ECG_filtered(R_peaks),...
     'ro',...
     'MarkerSize',8,...
     'LineWidth',1.5);


grid on;


title('Zoomed ECG R Peak Detection');


xlabel('Time (s)');

ylabel('Amplitude');


legend('Filtered ECG','R Peaks');


xlim([3 5]);



%% Save ECG features


save('ECG_features.mat',...
    'ECG_filtered',...
    'R_peaks',...
    'R_peak_time',...
    'RR',...
    'HeartRate',...
    'Fs');


disp('ECG processing completed successfully');

disp('ECG features saved to ECG_features.mat');