% 3D error maps (French and English) of the two summary slides for L. Chassagne
% -> assets/map3d_lisv_<lang>.png, assets/map3d_cambridge_<lang>.png (lang = fr, en)
% Run from this folder: matlab -batch "make_3d_figures"
% Inputs (read only): OPTI-6G/Final_Event/results/exp3_results.mat (UVSQ-LISV campaign, same data and drawing as
% exp3_3D_error_map_zone.png of the Final Event deck) and CAMBRIDGE/manuscript/figures/random_results.mat (blind test
% D3 of the TIM manuscript, as fig_random (a)).
function make_3d_figures()
% ---- hyperparameters ---------------------------------------------------------------------------------
FIG_W = 5.0; FIG_H = 4.15;     % inches, size of the figure on the slide
FN = 'Arial'; FS = 10.5;
VMAX = 10;                     % colour scale of the 3D error (cm), same on both slides
ZONE = 1.0;                    % LISV target zone |x|, |y| <= 1 m
T_LED = [0 0 2];               % LISV steered LED (m)
CODEBOOK = [16 90; 16 210; 16 330; 60 0; 64 60; 64 120; 60 180; 64 240; 64 300];   % K = 9 (deg: tilt, azimuth)
RES = 300;
TXT.fr = struct('cbar', 'Erreur de position 3D (cm)', 'led', 'LED orientable (K = 9)', ...
    'lisv', 'Modèle physique seul, PD vertical (%d positions)', 'true', 'Position réelle', ...
    'est', 'Position estimée', 'cam', 'Test en direct, %d positions aléatoires (K = 5)', 'comma', true);
TXT.en = struct('cbar', '3D position error (cm)', 'led', 'Steerable LED (K = 9)', ...
    'lisv', 'Physical model only, vertical PD (%d positions)', 'true', 'True position', ...
    'est', 'Estimated position', 'cam', 'Live test, %d random positions (K = 5)', 'comma', false);
% ------------------------------------------------------------------------------------------------------
here = fileparts(mfilename('fullpath'));
root = fileparts(here);
out = fullfile(here, 'assets');
cmap = turbo(256);
purple = [0.55 0.27 0.80];

L = load(fullfile(root, 'OPTI-6G', 'Final_Event', 'results', 'exp3_results.mat'));
V = L.S.vertical_K9_nadir;
m = abs(V.pos_true(:, 1)) <= ZONE + 1e-9 & abs(V.pos_true(:, 2)) <= ZONE + 1e-9;
P = V.pos_true(m, :);
eL = 100*V.pos(m, strcmp(V.estimators, 'NLS'));
fprintf('LISV: %d positions, median %.2f cm\n', size(P, 1), median(eL));
R = load(fullfile(root, 'CAMBRIDGE', 'manuscript', 'figures', 'random_results.mat'), 'D', 'E', 'e');
T = R.D.truth; Q = R.E.r; eC = R.e.err3d;
fprintf('Cambridge: %d positions, mean %.2f cm\n', numel(eC), mean(eC));

for lang = fieldnames(TXT)'
    t = TXT.(lang{1});
    % ------------------------------------------------------------ UVSQ-LISV (NLS, vertical PD, target zone)
    [f, ax] = new_axes(FIG_W, FIG_H);
    sq = ZONE*[-1 1 1 -1 -1; -1 -1 1 1 -1];
    for zc = [0.4 1.1]
        plot3(ax, sq(1, :), sq(2, :), zc*ones(1, 5), '--', 'Color', [0.15 0.15 0.15], 'LineWidth', 1);
    end
    for c = 1:4
        plot3(ax, sq(1, [c c]), sq(2, [c c]), [0.4 1.1], '--', 'Color', [0.15 0.15 0.15], 'LineWidth', 1);
    end
    for i = 1:size(CODEBOOK, 1)
        nt = [sind(CODEBOOK(i, 1))*cosd(CODEBOOK(i, 2)); sind(CODEBOOK(i, 1))*sind(CODEBOOK(i, 2)); -cosd(CODEBOOK(i, 1))];
        pE = T_LED(:) + 0.9*nt;
        plot3(ax, [T_LED(1) pE(1)], [T_LED(2) pE(2)], [T_LED(3) pE(3)], '-', 'Color', [purple 0.8], 'LineWidth', 1.6);
    end
    scatter3(ax, P(:, 1), P(:, 2), P(:, 3), 13, min(eL, VMAX), 'filled', 'MarkerEdgeColor', [0.25 0.25 0.25], 'LineWidth', 0.2);
    plot3(ax, T_LED(1), T_LED(2), T_LED(3), 'p', 'MarkerSize', 15, 'MarkerFaceColor', [1 0.8 0], 'MarkerEdgeColor', 'k');
    text(ax, 0.1, 0.05, 2.14, t.led, 'FontName', FN, 'FontSize', FS, 'FontWeight', 'bold');
    xlim(ax, [-1.2 1.2]); ylim(ax, [-1.2 1.2]); zlim(ax, [0 2.2]);
    xticks(ax, -1:1); yticks(ax, -1:1); zticks(ax, 0:0.5:2);
    view(ax, -38, 22); daspect(ax, [1 1 1]);
    title(ax, sprintf(t.lisv, size(P, 1)), 'FontWeight', 'normal', 'FontSize', FS);
    finish(f, ax, cmap, VMAX, FN, FS, t, fullfile(out, ['map3d_lisv_' lang{1} '.png']), RES);

    % ------------------------------------------------------------ Cambridge (blind test D3, estimated live, K = 5)
    [f, ax] = new_axes(FIG_W, FIG_H);
    col = @(v) cmap(max(1, min(256, round(v/VMAX*255) + 1)), :);
    for i = 1:size(T, 2)
        plot3(ax, [T(1, i) Q(1, i)], [T(2, i) Q(2, i)], [T(3, i) Q(3, i)], '-', 'Color', col(eC(i)), 'LineWidth', 1, ...
            'HandleVisibility', 'off');
    end
    h1 = scatter3(ax, T(1, :), T(2, :), T(3, :), 12, 'k', 'LineWidth', 0.5);
    h2 = scatter3(ax, Q(1, :), Q(2, :), Q(3, :), 13, min(eC, VMAX), 'filled', 'MarkerEdgeColor', [0.25 0.25 0.25], 'LineWidth', 0.2);
    lg = legend(ax, [h1 h2], {t.true, t.est}, 'Location', 'northoutside', ...
        'Orientation', 'horizontal', 'FontName', FN, 'FontSize', FS - 0.5, 'Box', 'off');
    lg.Title.String = sprintf(t.cam, numel(eC));
    lg.Title.FontWeight = 'normal'; lg.Title.FontSize = FS;
    xlim(ax, [0 1.4]); ylim(ax, [0 1.4]); zlim(ax, [0.9 1.4]);
    xticks(ax, 0:0.4:1.2); yticks(ax, 0:0.4:1.2); zticks(ax, 0.9:0.1:1.4);
    view(ax, -50, 22); daspect(ax, [1 1 0.6]);
    finish(f, ax, cmap, VMAX, FN, FS, t, fullfile(out, ['map3d_cambridge_' lang{1} '.png']), RES);
end
end

function [f, ax] = new_axes(w, h)
f = figure('Color', 'w', 'Units', 'inches', 'Position', [1 1 w h], 'Visible', 'off');
try
    f.Theme = 'light';
catch
end
ax = axes(f);
hold(ax, 'on'); grid(ax, 'on'); box(ax, 'off');
end

function finish(f, ax, cmap, vmax, fn, fs, t, file, res)
colormap(ax, cmap); clim(ax, [0 vmax]);
cb = colorbar(ax);
cb.Label.String = t.cbar;
cb.Ticks = 0:2:vmax;
cb.TickLabels{end} = ['\geq' num2str(vmax)];
cb.FontName = fn; cb.FontSize = fs; cb.Label.FontSize = fs;
xlabel(ax, 'x (m)'); ylabel(ax, 'y (m)'); zlabel(ax, 'z (m)');
set(ax, 'FontName', fn, 'FontSize', fs, 'LineWidth', 0.8, 'GridAlpha', 0.18, 'Layer', 'top');
ax.XAxis.TickLabelFormat = '%g'; ax.YAxis.TickLabelFormat = '%g'; ax.ZAxis.TickLabelFormat = '%g';
if t.comma   % decimal comma on the tick labels (French)
    ax.XTickLabel = strrep(ax.XTickLabel, '.', ','); ax.YTickLabel = strrep(ax.YTickLabel, '.', ',');
    ax.ZTickLabel = strrep(ax.ZTickLabel, '.', ',');
end
exportgraphics(f, file, 'Resolution', res, 'BackgroundColor', 'white');
close(f);
fprintf('saved %s\n', file);
end
