package flatout.com;

import android.app.AlertDialog;
import android.app.Dialog;
import android.content.Context;
import android.content.DialogInterface;
import android.graphics.Canvas;
import android.graphics.Color;
import android.graphics.Paint;
import android.graphics.RectF;
import android.graphics.drawable.ColorDrawable;
import android.view.DisplayCutout;
import android.view.MotionEvent;
import android.view.View;
import android.view.Window;
import android.view.WindowManager;
import android.widget.Button;
import android.widget.LinearLayout;
import android.widget.ScrollView;
import android.widget.SeekBar;
import android.widget.Switch;
import android.widget.TextView;

import java.util.ArrayList;

/** Transactional editor: only the supplied draft is changed until Save is pressed. */
public final class ControlsEditor {
    public interface PreviewRenderer {
        void draw(Canvas canvas, ControlsLayout layout, boolean race, int selected);
    }
    interface Callback { void apply(ControlPresets updated); }

    private ControlsEditor() { }

    static Editor show(Context context, ControlsLayout.Viewport viewport, boolean race,
                       ControlPresets presets, PreviewRenderer renderer, Callback onSave) {
        Editor editor = new Editor(context, viewport, race, presets, renderer, onSave);
        editor.show();
        return editor;
    }

    static final class Editor {
        private static final int MIN_PERCENT = Math.round(ControlCustomization.MIN_SIZE * 100);
        private static final int MAX_PERCENT = Math.round(ControlCustomization.MAX_SIZE * 100);
        private final Context context;
        private ControlsLayout.Viewport viewport;
        private final ControlPresets presets;
        private ControlCustomization draft;
        private final PreviewRenderer renderer;
        private final Callback onSave;
        final Dialog dialog;
        private AlertDialog choicesDialog;
        private final ArrayList<Integer> ids = new ArrayList<>();
        private boolean race, updating;
        private int selected = -1;
        private Button raceTab, menuTab;
        private Button controls, shapeButton;
        private TextView sizeLabel, aspectLabel;
        private SeekBar size, aspect;
        private Switch visibility;
        private ScrollView options;
        private Preview preview;

        Editor(Context context, ControlsLayout.Viewport viewport, boolean race, ControlPresets presets,
               PreviewRenderer renderer, Callback onSave) {
            this.context = context;
            this.viewport = viewport;
            this.race = race;
            this.presets = presets;
            this.renderer = renderer;
            this.onSave = onSave;
            dialog = new Dialog(context);
            dialog.requestWindowFeature(Window.FEATURE_NO_TITLE);
        }

        void setViewport(ControlsLayout.Viewport viewport) {
            this.viewport = viewport;
            preview.cancelDrag();
            preview.invalidate();
        }

        private int dp(float value) {
            return (int) (value * context.getResources().getDisplayMetrics().density + .5f);
        }
        private TextView label(String value, int sp) {
            TextView result = new TextView(context);
            result.setText(value);
            result.setTextColor(Color.WHITE);
            result.setTextSize(sp);
            return result;
        }
        private Button button(String text) {
            Button result = new Button(context);
            result.setText(text);
            result.setAllCaps(false);
            return result;
        }
        private void show() {
            LinearLayout root = new LinearLayout(context);
            root.setOrientation(LinearLayout.HORIZONTAL);
            root.setMotionEventSplittingEnabled(false);
            root.setBackgroundColor(Color.rgb(18, 22, 28));
            root.addOnAttachStateChangeListener(new View.OnAttachStateChangeListener() {
                @Override public void onViewAttachedToWindow(View view) { }
                @Override public void onViewDetachedFromWindow(View view) {
                    if (choicesDialog != null) choicesDialog.dismiss();
                }
            });
            root.setOnApplyWindowInsetsListener((view, insets) -> {
                DisplayCutout cutout = insets.getDisplayCutout();
                if (cutout == null) view.setPadding(0, 0, 0, 0);
                else view.setPadding(cutout.getSafeInsetLeft(), cutout.getSafeInsetTop(),
                        cutout.getSafeInsetRight(), cutout.getSafeInsetBottom());
                return insets;
            });
            preview = new Preview(context);
            root.addView(preview, new LinearLayout.LayoutParams(0, -1, 1));

            LinearLayout sidebar = new LinearLayout(context);
            sidebar.setOrientation(LinearLayout.VERTICAL);
            sidebar.setMotionEventSplittingEnabled(false);
            sidebar.setPadding(dp(8), dp(6), dp(8), dp(6));
            root.addView(sidebar, new LinearLayout.LayoutParams(dp(245), -1));
            TextView title = label(L.s(R.string.controls_editor_01), 18);
            sidebar.addView(title);
            LinearLayout tabs = new LinearLayout(context);
            raceTab = button(L.s(R.string.controls_editor_02)); menuTab = button(L.s(R.string.controls_editor_03));
            tabs.addView(raceTab, new LinearLayout.LayoutParams(0, dp(48), 1));
            tabs.addView(menuTab, new LinearLayout.LayoutParams(0, dp(48), 1));
            sidebar.addView(tabs);
            raceTab.setOnClickListener(new View.OnClickListener() {
                @Override public void onClick(View v) { changeCategory(true); }
            });
            menuTab.setOnClickListener(new View.OnClickListener() {
                @Override public void onClick(View v) { changeCategory(false); }
            });
            controls = button("");
            sidebar.addView(controls, new LinearLayout.LayoutParams(-1, dp(48)));
            controls.setOnClickListener(v -> showControls());
            options = new ScrollView(context);
            sidebar.addView(options, new LinearLayout.LayoutParams(-1, 0, 1));
            LinearLayout panel = new LinearLayout(context);
            panel.setOrientation(LinearLayout.VERTICAL);
            panel.setMotionEventSplittingEnabled(false);
            options.addView(panel);
            visibility = new Switch(context);
            visibility.setText(L.s(R.string.controls_editor_04));
            visibility.setTextColor(Color.WHITE);
            visibility.setMinHeight(dp(44));
            panel.addView(visibility);
            visibility.setOnCheckedChangeListener((view, checked) -> {
                if (!updating && selected >= 0) {
                    preview.cancelDrag();
                    draft.setHidden(Editor.this.race, selected, !checked);
                    refreshSelection();
                }
            });
            shapeButton = button("");
            panel.addView(shapeButton, new LinearLayout.LayoutParams(-1, dp(48)));
            shapeButton.setOnClickListener(v -> showShapes());
            aspectLabel = label("", 14);
            panel.addView(aspectLabel);
            aspect = new SeekBar(context);
            aspect.setMax(Math.round((ControlCustomization.MAX_ASPECT_RATIO
                    - ControlCustomization.MIN_ASPECT_RATIO) * 100));
            panel.addView(aspect);
            aspect.setOnSeekBarChangeListener(new SeekBar.OnSeekBarChangeListener() {
                @Override public void onProgressChanged(SeekBar bar, int progress, boolean fromUser) {
                    if (fromUser && selected >= 0) {
                        preview.cancelDrag();
                        draft.setAspectRatio(Editor.this.race, selected,
                                ControlCustomization.MIN_ASPECT_RATIO + progress / 100f);
                        refreshSelection();
                    }
                }
                @Override public void onStartTrackingTouch(SeekBar bar) { preview.cancelDrag(); }
                @Override public void onStopTrackingTouch(SeekBar bar) { }
            });
            sizeLabel = label("", 14);
            panel.addView(sizeLabel);
            size = new SeekBar(context);
            size.setMax(MAX_PERCENT - MIN_PERCENT);
            panel.addView(size);
            size.setOnSeekBarChangeListener(new SeekBar.OnSeekBarChangeListener() {
                @Override public void onProgressChanged(SeekBar bar, int progress, boolean fromUser) {
                    if (fromUser && selected >= 0) {
                        preview.cancelDrag();
                        draft.setSize(Editor.this.race, selected, (MIN_PERCENT + progress) / 100f);
                        refreshSelection();
                    }
                }
                @Override public void onStartTrackingTouch(SeekBar bar) { preview.cancelDrag(); }
                @Override public void onStopTrackingTouch(SeekBar bar) { }
            });
            TextView hint = label(L.s(R.string.controls_editor_05), 13);
            panel.addView(hint);
            Button reset = button(L.s(R.string.controls_editor_06));
            panel.addView(reset);
            reset.setOnClickListener(new View.OnClickListener() {
                @Override public void onClick(View v) {
                    preview.cancelDrag();
                    draft.reset(Editor.this.race);
                    refreshSelection();
                }
            });
            LinearLayout actions = new LinearLayout(context);
            Button cancel = button(L.s(R.string.controls_editor_07)), save = button(L.s(R.string.controls_editor_08));
            actions.addView(cancel, new LinearLayout.LayoutParams(0, dp(50), 1));
            actions.addView(save, new LinearLayout.LayoutParams(0, dp(50), 1));
            sidebar.addView(actions);
            cancel.setOnClickListener(new View.OnClickListener() {
                @Override public void onClick(View v) { dialog.dismiss(); }
            });
            save.setOnClickListener(new View.OnClickListener() {
                @Override public void onClick(View v) {
                    onSave.apply(presets);
                    dialog.dismiss();
                }
            });
            dialog.setContentView(root);
            Window window = dialog.getWindow();
            if (window != null) {
                window.setBackgroundDrawable(new ColorDrawable(Color.TRANSPARENT));
                window.setLayout(WindowManager.LayoutParams.MATCH_PARENT, WindowManager.LayoutParams.MATCH_PARENT);
                window.getDecorView().setSystemUiVisibility(View.SYSTEM_UI_FLAG_FULLSCREEN
                        | View.SYSTEM_UI_FLAG_HIDE_NAVIGATION | View.SYSTEM_UI_FLAG_IMMERSIVE_STICKY
                        | View.SYSTEM_UI_FLAG_LAYOUT_FULLSCREEN | View.SYSTEM_UI_FLAG_LAYOUT_HIDE_NAVIGATION
                        | View.SYSTEM_UI_FLAG_LAYOUT_STABLE);
            }
            changeCategory(race);
            dialog.show();
            if (window != null) window.setLayout(WindowManager.LayoutParams.MATCH_PARENT,
                    WindowManager.LayoutParams.MATCH_PARENT);
        }
        private void changeCategory(boolean newRace) {
            preview.cancelDrag();
            race = newRace;
            draft = presets.forMode(race);
            ids.clear();
            for (int id = 0; id < ControlsLayout.COUNT; id++) {
                if (draft.editable(id, race)) {
                    ids.add(id);
                }
            }
            selected = ids.isEmpty() ? -1 : ids.get(0);
            raceTab.setEnabled(!race);
            menuTab.setEnabled(race);
            refreshSelection();
            options.scrollTo(0, 0);
        }
        private void select(int id) {
            if (!ids.contains(id)) return;
            preview.cancelDrag();
            boolean changed = selected != id;
            selected = id;
            refreshSelection();
            if (changed) options.scrollTo(0, 0);
        }
        private void showControls() {
            preview.cancelDrag();
            final boolean category = race;
            final Integer[] choices = ids.toArray(new Integer[0]);
            String[] labels = new String[choices.length];
            for (int i = 0; i < choices.length; i++) {
                int id = choices[i];
                labels[i] = ControlsLayout.descriptionFor(id, category, draft.isFlatOutUp())
                        + (draft.isHidden(category, id) ? L.s(R.string.controls_editor_09) : "");
            }
            showChoices(L.s(R.string.controls_editor_10), labels, (dialog, which) -> {
                if (race == category && which >= 0 && which < choices.length) select(choices[which]);
            });
        }
        private static final String[] SHAPE_NAMES = {
                L.s(R.string.controls_editor_11), L.s(R.string.controls_editor_12), L.s(R.string.controls_editor_13), L.s(R.string.controls_editor_14), L.s(R.string.controls_editor_15)
        };
        private static final ControlCustomization.ButtonShape[] SHAPES = {
                ControlCustomization.ButtonShape.DEFAULT, ControlCustomization.ButtonShape.CIRCLE,
                ControlCustomization.ButtonShape.OVAL, ControlCustomization.ButtonShape.SQUARE,
                ControlCustomization.ButtonShape.RECTANGLE
        };
        private void showShapes() {
            if (selected < 0) return;
            preview.cancelDrag();
            final boolean category = race;
            final int id = selected;
            showChoices(L.s(R.string.controls_editor_16), SHAPE_NAMES, (dialog, which) -> {
                if (race == category && selected == id && which >= 0 && which < SHAPES.length) {
                    draft.setShape(category, id, SHAPES[which]);
                    refreshSelection();
                }
            });
        }
        private void showChoices(String title, String[] items, DialogInterface.OnClickListener selectItem) {
            if (choicesDialog != null) return;
            choicesDialog = new AlertDialog.Builder(context).setTitle(title).setItems(items, selectItem)
                    .setNegativeButton(L.s(R.string.controls_editor_07), null).create();
            choicesDialog.setOnDismissListener(dialog -> {
                if (choicesDialog == dialog) choicesDialog = null;
            });
            choicesDialog.show();
        }
        private void refreshSelection() {
            boolean enabled = selected >= 0;
            updating = true;
            controls.setEnabled(!ids.isEmpty());
            size.setEnabled(enabled);
            visibility.setEnabled(enabled);
            shapeButton.setEnabled(enabled);
            if (enabled) {
                controls.setText(L.s(R.string.controls_editor_17) + ControlsLayout.descriptionFor(selected, race, draft.isFlatOutUp())
                        + (draft.isHidden(race, selected) ? L.s(R.string.controls_editor_09) : "") + " ▾");
                ControlCustomization.ButtonShape selectedShape = draft.shape(race, selected);
                int shapeIndex = 0;
                for (int i = 0; i < SHAPES.length; i++)
                    if (SHAPES[i] == selectedShape) shapeIndex = i;
                shapeButton.setText(L.s(R.string.controls_editor_18) + SHAPE_NAMES[shapeIndex] + " ▾");
                boolean hasAspect = selectedShape.hasAspectRatio();
                aspectLabel.setVisibility(hasAspect ? View.VISIBLE : View.GONE);
                aspect.setVisibility(hasAspect ? View.VISIBLE : View.GONE);
                float ratio = draft.aspectRatio(race, selected);
                aspectLabel.setText(L.s(R.string.controls_editor_19) + Math.round(ratio * 100) + "%");
                aspect.setProgress(Math.round((ratio - ControlCustomization.MIN_ASPECT_RATIO) * 100));
                int percent = Math.round(draft.size(race, selected) * 100);
                sizeLabel.setText(L.s(R.string.controls_editor_20) + percent + "%");
                size.setProgress(percent - MIN_PERCENT);
                visibility.setChecked(!draft.isHidden(race, selected));
            } else {
                controls.setText(L.s(R.string.controls_editor_21));
                shapeButton.setText(L.s(R.string.controls_editor_22));
                aspectLabel.setVisibility(View.GONE);
                aspect.setVisibility(View.GONE);
                sizeLabel.setText(L.s(R.string.controls_editor_23));
                visibility.setChecked(false);
            }
            updating = false;
            preview.invalidate();
        }
        private ControlsLayout layout() {
            return new ControlsLayout(viewport,
                    2 * context.getResources().getDisplayMetrics().density, presets);
        }
        private final class Preview extends View {
            private final Paint paint = new Paint(Paint.ANTI_ALIAS_FLAG);
            private float scale, left, top, dragX, dragY;
            private int dragging = -1, pointer = -1;
            Preview(Context context) { super(context); setBackgroundColor(Color.rgb(31, 39, 48)); }
            void cancelDrag() {
                dragging = -1;
                pointer = -1;
            }
            @Override protected void onSizeChanged(int w, int h, int oldWidth, int oldHeight) {
                super.onSizeChanged(w, h, oldWidth, oldHeight);
                cancelDrag();
            }
            private void geometry() {
                if (viewport.width == 0 || viewport.height == 0) {
                    scale = 0;
                    return;
                }
                scale = Math.min(getWidth() / (float) viewport.width, getHeight() / (float) viewport.height);
                left = (getWidth() - viewport.width * scale) / 2;
                top = (getHeight() - viewport.height * scale) / 2;
            }
            @Override protected void onDraw(Canvas canvas) {
                super.onDraw(canvas);
                geometry();
                if (scale <= 0) return;
                canvas.save();
                canvas.translate(left, top);
                canvas.scale(scale, scale);
                canvas.clipRect(0, 0, viewport.width, viewport.height);
                canvas.drawColor(Color.rgb(48, 58, 68));
                ControlsLayout layout = Editor.this.layout();
                renderer.draw(canvas, layout, race, selected);
                if (selected >= 0) {
                    ControlsLayout.Shape shape = layout.shape(selected, race);
                    if (shape != null) {
                        paint.setColor(Color.YELLOW);
                        paint.setStyle(Paint.Style.STROKE);
                        paint.setStrokeWidth(Math.max(2 / scale, 2));
                        if (shape.ellipse || shape.circle) {
                            canvas.drawOval(new RectF(shape.left, shape.top, shape.right, shape.bottom), paint);
                        } else {
                            canvas.drawRoundRect(new RectF(shape.left, shape.top, shape.right, shape.bottom),
                                    shape.radius, shape.radius, paint);
                        }
                        paint.setStyle(Paint.Style.FILL);
                    }
                }
                canvas.restore();
            }
            @Override public boolean onTouchEvent(MotionEvent event) {
                geometry();
                if (scale <= 0) return false;
                int index = event.getActionIndex();
                switch (event.getActionMasked()) {
                    case MotionEvent.ACTION_DOWN:
                        float x = (event.getX(index) - left) / scale;
                        float y = (event.getY(index) - top) / scale;
                        if (x < 0 || x > viewport.width || y < 0 || y > viewport.height) return false;
                        ControlsLayout layout = Editor.this.layout();
                        int hit = layout.previewHit(x, y, race, selected, dp(12) / scale);
                        if (hit < 0) return true;
                        select(hit);
                        ControlsLayout.Shape shape = layout.shape(hit, race);
                        dragging = hit;
                        pointer = event.getPointerId(index);
                        dragX = x - shape.cx(); dragY = y - shape.cy();
                        return true;
                    case MotionEvent.ACTION_MOVE:
                        index = event.findPointerIndex(pointer);
                        if (dragging >= 0 && index >= 0) {
                            float positionX = (event.getX(index) - left) / scale - dragX;
                            float positionY = (event.getY(index) - top) / scale - dragY;
                            boolean fullScreen = draft.isFlatOutUp();
                            draft.setPosition(race, dragging, viewport.relativeX(positionX, fullScreen),
                                    viewport.relativeY(positionY, fullScreen));
                            invalidate();
                        }
                        return true;
                    case MotionEvent.ACTION_POINTER_UP:
                        if (event.getPointerId(index) != pointer) return true;
                        // The active finger ends the drag even if another finger remains down.
                    case MotionEvent.ACTION_UP:
                    case MotionEvent.ACTION_CANCEL:
                        cancelDrag();
                        return true;
                    default: return true;
                }
            }
        }
    }
}
