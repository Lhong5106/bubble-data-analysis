function make_davis_movies
% Make velocity and correlation movies from a sequence of DaVis .dat files.
% Run make_davis_movies, then select the exports from ONE time sequence.
% Expected columns: x [mm], y [mm], Vx [m/s], Vy [m/s], correlation, isValid.
% Expected header: four lines, as in plot_davis_velocity.m.

fps = 20;                 % Playback frames/second; lower = slower movie.
frameStep = 1;            % 1 includes every file; 2 includes every other file.
vectorSkip = 4;           % Show every fourth vector in each direction.
secondsPerField = [];     % Optional time between successive exported fields.
                          % Leave [] to label by sequence position only.
speedLimits = [0 0.2];         % [] uses [0, maximum valid speed across all frames].
correlationLimits = [];   % [] uses the correlation range across all frames.

[files, folder] = uigetfile('*.dat', ...
    'Select DaVis exports from one sequence (Ctrl+A selects all)', ...
    'MultiSelect', 'on');
if isequal(files, 0), return; end
if ischar(files), files = {files}; end
files = naturalOrder(files);
assert(fps > 0 && isfinite(fps), 'fps must be positive and finite.');
assert(frameStep >= 1 && frameStep == fix(frameStep), ...
    'frameStep must be a positive integer.');
assert(vectorSkip >= 1 && vectorSkip == fix(vectorSkip), ...
    'vectorSkip must be a positive integer.');
assert(isempty(secondsPerField) || (isscalar(secondsPerField) && ...
    isfinite(secondsPerField) && secondsPerField > 0), ...
    'secondsPerField must be empty or a positive number.');
positions = 1:frameStep:numel(files);
files = files(positions);
nFrames = numel(files);

% Scan first: fixed scales prevent a constant value changing color over time.
maxSpeed = 0; minC = Inf; maxC = -Inf;
fprintf('Checking %d fields and finding fixed color scales...\n', nFrames);
for k = 1:nFrames
    [X, Y, U, V, C] = readField(fullfile(folder, files{k}));
    if k == 1
        X0 = X; Y0 = Y;
    else
        assert(isequal(X, X0) && isequal(Y, Y0), ...
            'Grid changed in %s. Select files from one sequence.', files{k});
    end
    s = hypot(U, V); s = s(isfinite(s));
    c = C(isfinite(C));
    if ~isempty(s), maxSpeed = max(maxSpeed, max(s)); end
    if ~isempty(c), minC = min(minC, min(c)); maxC = max(maxC, max(c)); end
end
if isempty(speedLimits), speedLimits = [0, max(maxSpeed, eps)]; end
if isempty(correlationLimits)
    if ~isfinite(minC)
        correlationLimits = [0 1];
    elseif minC == maxC
        correlationLimits = [minC, minC + max(1, abs(minC))*0.01];
    else
        correlationLimits = [minC maxC];
    end
end
assert(numel(speedLimits) == 2 && all(isfinite(speedLimits)) && ...
    speedLimits(2) > speedLimits(1), 'speedLimits must be [min max].');
assert(numel(correlationLimits) == 2 && all(isfinite(correlationLimits)) && ...
    correlationLimits(2) > correlationLimits(1), ...
    'correlationLimits must be [min max].');

% A new output directory each run protects both raw exports and older movies.
outFolder = fullfile(folder, ['davis_movies_' datestr(now, 'yyyymmdd_HHMMSS')]);
baseFolder = outFolder; suffix = 1;
while exist(outFolder, 'dir')
    outFolder = sprintf('%s_%d', baseFolder, suffix); suffix = suffix + 1;
end
mkdir(outFolder);
profiles = VideoWriter.getProfiles();
if any(strcmp({profiles.Name}, 'MPEG-4'))
    profile = 'MPEG-4'; extension = '.mp4';
else
    profile = 'Motion JPEG AVI'; extension = '.avi';
end
velocityPath = fullfile(outFolder, ['velocity' extension]);
correlationPath = fullfile(outFolder, ['correlation' extension]);
velocityWriter = VideoWriter(velocityPath, profile);
correlationWriter = VideoWriter(correlationPath, profile);
velocityWriter.FrameRate = fps; correlationWriter.FrameRate = fps;
velocityWriter.Quality = 95; correlationWriter.Quality = 95;
% Close files even if reading/rendering is interrupted.
writerCleanup = onCleanup(@() closeWriters(velocityWriter, correlationWriter));
open(velocityWriter); open(correlationWriter);

[X, Y, U, V, C] = readField(fullfile(folder, files{1}));
figV = figure('Name', 'Velocity movie', 'Color', 'w', ...
    'Position', [80 80 960 720], 'Resize', 'off', 'MenuBar', 'none', 'ToolBar', 'none');
axV = axes('Parent', figV);
hV = surface(axV, X, Y, zeros(size(X)), hypot(U,V), 'EdgeColor', 'none');
view(axV, 2); hold(axV, 'on');
rows = 1:vectorSkip:size(X,1); cols = 1:vectorSkip:size(X,2);
% Fixed arrow conversion: the largest valid speed spans two sampled spacings.
dx = median(abs(diff(X(1,:)))); dy = median(abs(diff(Y(:,1))));
arrowScale = 2*vectorSkip*min(dx, dy)/max(maxSpeed, eps);
arrows = quiver(axV, X(rows,cols), Y(rows,cols), ...
    U(rows,cols)*arrowScale, V(rows,cols)*arrowScale, 0, 'k');
axis(axV, 'equal'); axis(axV, 'tight'); axis(axV, 'manual');
xlabel(axV, 'x [mm]'); ylabel(axV, 'y [mm]');
colormap(axV, parula(256)); caxis(axV, speedLimits);
cb = colorbar(axV); cb.Label.String = 'Speed [m/s]';
titleV = title(axV, '', 'Interpreter', 'none');

figC = figure('Name', 'Correlation movie', 'Color', 'w', ...
    'Position', [120 100 960 720], 'Resize', 'off', 'MenuBar', 'none', 'ToolBar', 'none');
axC = axes('Parent', figC);
hC = surface(axC, X, Y, zeros(size(X)), C, 'EdgeColor', 'none');
view(axC, 2); axis(axC, 'equal'); axis(axC, 'tight'); axis(axC, 'manual');
xlabel(axC, 'x [mm]'); ylabel(axC, 'y [mm]');
colormap(axC, parula(256)); caxis(axC, correlationLimits);
cb = colorbar(axC); cb.Label.String = 'Correlation value';
titleC = title(axC, '', 'Interpreter', 'none');

fprintf('Writing %d frames at %g playback fps...\n', nFrames, fps);
for k = 1:nFrames
    [~, ~, U, V, C] = readField(fullfile(folder, files{k}));
    set(hV, 'CData', hypot(U,V));
    set(arrows, 'UData', U(rows,cols)*arrowScale, ...
        'VData', V(rows,cols)*arrowScale);
    set(hC, 'CData', C);
    label = sprintf('%s | frame %d/%d', files{k}, k, nFrames);
    if ~isempty(secondsPerField)
        label = sprintf('%s | t = %.6g s', label, ...
            (positions(k)-1)*secondsPerField);
    end
    set(titleV, 'String', ['Velocity | ' label]);
    set(titleC, 'String', ['Correlation | ' label]);
    drawnow;
    writeVideo(velocityWriter, getframe(figV));
    writeVideo(correlationWriter, getframe(figC));
    if mod(k, 50) == 0 || k == nFrames
        fprintf('Wrote frame %d/%d\n', k, nFrames);
    end
end
clear writerCleanup;  % Finalize both movies before reporting success.
fprintf('Saved:\n%s\n%s\n', velocityPath, correlationPath);
end

function [X, Y, U, V, C] = readField(path)
data = readmatrix(path, 'FileType', 'text', 'NumHeaderLines', 4);
assert(size(data,2) == 6 && ~isempty(data), ...
    'Expected six numeric columns after four header lines: %s', path);
assert(all(all(isfinite(data(:,1:2)))), 'Invalid coordinates in %s', path);
% Sort coordinates to tolerate either x-fastest or y-fastest export ordering.
data = sortrows(data, [2 1]);
nx = numel(unique(data(:,1))); ny = numel(unique(data(:,2)));
assert(nx > 1 && ny > 1 && size(data,1) == nx*ny && ...
    size(unique(data(:,1:2), 'rows'),1) == nx*ny, ...
    'Expected one complete rectangular 2-D grid: %s', path);
X = reshape(data(:,1), nx, ny).'; Y = reshape(data(:,2), nx, ny).';
U = reshape(data(:,3), nx, ny).'; V = reshape(data(:,4), nx, ny).';
C = reshape(data(:,5), nx, ny).';
valid = reshape(isfinite(data(:,6)) & data(:,6) ~= 0, nx, ny).';
valid = valid & isfinite(U) & isfinite(V);
U(~valid) = NaN; V(~valid) = NaN;
C(~isfinite(C)) = NaN;  % Keep finite correlation at invalid vectors visible.
end

function files = naturalOrder(files)
% B2.dat precedes B10.dat, including names with several numerical sections.
keys = cell(size(files));
for k = 1:numel(files)
    key = lower(files{k});
    [starts, stops, tokens] = regexp(key, '\d+', 'start', 'end', 'match');
    for j = numel(tokens):-1:1
        key = [key(1:starts(j)-1), sprintf('%020.0f', str2double(tokens{j})), ...
            key(stops(j)+1:end)];
    end
    keys{k} = key;
end
[~, order] = sort(keys); files = files(order);
end

function closeWriters(a, b)
close(a); close(b);
end
