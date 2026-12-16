package com.tasksplanner.app;

import android.app.Activity;
import android.app.AlarmManager;
import android.app.AlertDialog;
import android.app.TimePickerDialog;
import android.content.ActivityNotFoundException;
import android.content.Intent;
import android.content.pm.PackageManager;
import android.graphics.Color;
import android.net.Uri;
import android.os.Build;
import android.os.Bundle;
import android.provider.Settings;
import android.view.Gravity;
import android.view.View;
import android.view.WindowInsets;
import android.webkit.WebChromeClient;
import android.webkit.JsPromptResult;
import android.webkit.ValueCallback;
import android.webkit.WebChromeClient.FileChooserParams;
import org.json.JSONObject;
import org.json.JSONArray;
import java.nio.charset.StandardCharsets;
import java.io.OutputStream;
import android.webkit.WebResourceError;
import android.webkit.WebResourceRequest;
import android.webkit.WebResourceResponse;
import android.webkit.WebSettings;
import android.webkit.WebView;
import android.webkit.WebViewClient;
import android.widget.Button;
import android.widget.FrameLayout;
import android.widget.LinearLayout;
import android.widget.ProgressBar;
import android.widget.TextView;
import android.widget.Toast;
import java.util.Calendar;

public class MainActivity extends Activity {
    private static final String HOME = "https://tasks-planner-two.vercel.app/";
    private static final int NOTIFICATION_REQUEST = 8;
    private WebView web;
    private ProgressBar progress;
    private LinearLayout errorPanel;
    private byte[] pendingExport;
    private ValueCallback<Uri[]> fileCallback;
    private static final int EXPORT_REQUEST = 41, IMPORT_REQUEST = 42, REMINDERS_PERMISSION = 43;

    private int dp(int value) { return Math.round(value * getResources().getDisplayMetrics().density); }

    @Override public void onCreate(Bundle saved) {
        super.onCreate(saved);
        getWindow().setStatusBarColor(0xff191e1b);
        getWindow().setNavigationBarColor(0xff191e1b);
        LinearLayout root = new LinearLayout(this);
        root.setOrientation(LinearLayout.VERTICAL);
        root.setBackgroundColor(0xff191e1b);
        root.setOnApplyWindowInsetsListener((view, insets) -> {
            if (Build.VERSION.SDK_INT >= 30) {
                android.graphics.Insets safe = insets.getInsets(WindowInsets.Type.systemBars() | WindowInsets.Type.ime());
                view.setPadding(safe.left, safe.top, safe.right, safe.bottom);
            } else {
                view.setPadding(insets.getSystemWindowInsetLeft(), insets.getSystemWindowInsetTop(), insets.getSystemWindowInsetRight(), insets.getSystemWindowInsetBottom());
            }
            return insets;
        });
        LinearLayout bar = new LinearLayout(this);
        bar.setGravity(Gravity.CENTER_VERTICAL);
        bar.setPadding(dp(16), dp(4), dp(8), dp(4));
        TextView title = new TextView(this);
        title.setText("Tasks Planner");
        title.setTextSize(17);
        title.setTextColor(0xffd8efc0);
        title.setTypeface(null, android.graphics.Typeface.BOLD);
        bar.addView(title, new LinearLayout.LayoutParams(0, dp(48), 1));
        title.setGravity(Gravity.CENTER_VERTICAL);
        Button alarmButton = new Button(this);
        alarmButton.setText("Despertador");
        alarmButton.setTextSize(12);
        alarmButton.setAllCaps(false);
        alarmButton.setOnClickListener(v -> alarm());
        bar.addView(alarmButton);
        root.addView(bar);
        progress = new ProgressBar(this, null, android.R.attr.progressBarStyleHorizontal);
        root.addView(progress, new LinearLayout.LayoutParams(-1, dp(3)));
        FrameLayout content = new FrameLayout(this);
        content.setBackgroundColor(0xfff5f4ef);
        web = new WebView(this);
        web.setBackgroundColor(0xfff5f4ef);
        web.setImportantForAutofill(View.IMPORTANT_FOR_AUTOFILL_YES);
        WebSettings settings = web.getSettings();
        settings.setJavaScriptEnabled(true);
        settings.setDomStorageEnabled(true);
        settings.setAllowFileAccess(false);
        settings.setAllowContentAccess(false);
        settings.setMixedContentMode(WebSettings.MIXED_CONTENT_NEVER_ALLOW);
        settings.setSupportMultipleWindows(false);
        settings.setBuiltInZoomControls(true);
        settings.setDisplayZoomControls(false);
        settings.setTextZoom(100);
        settings.setUserAgentString(settings.getUserAgentString() + " TasksPlannerAndroid/" + BuildConfig.VERSION);
        web.setWebChromeClient(new WebChromeClient() {
            @Override public boolean onJsPrompt(WebView view, String url, String message, String payload, JsPromptResult result) {
                if (!"__tasks_planner_native__".equals(message)) return false;
                Uri origin = Uri.parse(url);
                if (!"https".equals(origin.getScheme()) || !"tasks-planner-two.vercel.app".equals(origin.getHost()) || (origin.getPort() != -1 && origin.getPort() != 443)) {
                    result.cancel(); return true;
                }
                try {
                    if (payload == null || payload.length() > 4000000) throw new IllegalArgumentException();
                    JSONObject request = new JSONObject(payload);
                    String action = request.getString("action");
                    if ("export".equals(action)) {
                        if (pendingExport != null) throw new IllegalStateException();
                        String mime = request.getString("mime"), name = request.getString("name");
                        if (!("text/calendar".equals(mime) || "application/json".equals(mime)) || !name.matches("[a-zA-Z0-9_.-]{1,120}")) throw new IllegalArgumentException();
                        byte[] bytes = request.getString("content").getBytes(StandardCharsets.UTF_8);
                        if (bytes.length > 4000000) throw new IllegalArgumentException();
                        Intent save = new Intent(Intent.ACTION_CREATE_DOCUMENT).addCategory(Intent.CATEGORY_OPENABLE).setType(mime).putExtra(Intent.EXTRA_TITLE, name);
                        startActivityForResult(save, EXPORT_REQUEST);
                        pendingExport = bytes;
                    } else if ("reminders".equals(action)) {
                        ReminderReceiver.replace(MainActivity.this, request.getJSONArray("items"));
                    } else if ("status".equals(action)) {
                        JSONObject status = new JSONObject();
                        status.put("ok", true); status.put("version", BuildConfig.VERSION); status.put("build", BuildConfig.BUILD_TYPE);
                        android.app.NotificationManager notifications = (android.app.NotificationManager) getSystemService(NOTIFICATION_SERVICE);
                        AlarmManager alarms = (AlarmManager) getSystemService(ALARM_SERVICE);
                        status.put("notifications", notifications.areNotificationsEnabled());
                        status.put("exactAlarms", Build.VERSION.SDK_INT < 31 || alarms.canScheduleExactAlarms());
                        result.confirm(status.toString()); return true;
                    } else if ("notification-settings".equals(action)) {
                        startActivity(new Intent(Settings.ACTION_APP_NOTIFICATION_SETTINGS).putExtra(Settings.EXTRA_APP_PACKAGE, getPackageName()));
                    } else if ("notification-permission".equals(action)) {
                        if (Build.VERSION.SDK_INT >= 33 && checkSelfPermission("android.permission.POST_NOTIFICATIONS") != PackageManager.PERMISSION_GRANTED) {
                            requestPermissions(new String[]{"android.permission.POST_NOTIFICATIONS"}, REMINDERS_PERMISSION);
                        } else {
                            Toast.makeText(MainActivity.this, "Notificaciones habilitadas. Revisa también los permisos de batería del sistema.", Toast.LENGTH_LONG).show();
                        }
                    } else throw new IllegalArgumentException();
                    result.confirm("{\"ok\":true}");
                } catch (Exception exception) { result.confirm("{\"ok\":false}"); }
                return true;
            }
            @Override public boolean onShowFileChooser(WebView view, ValueCallback<Uri[]> callback, FileChooserParams params) {
                if (fileCallback != null) fileCallback.onReceiveValue(null);
                fileCallback = callback;
                try {
                    boolean calendar = false;
                    for (String type : params.getAcceptTypes()) {
                        if (type != null && (type.contains("text/calendar") || type.contains(".ics"))) calendar = true;
                    }
                    Intent picker = new Intent(Intent.ACTION_OPEN_DOCUMENT).addCategory(Intent.CATEGORY_OPENABLE);
                    if (calendar) picker.setType("*/*").putExtra(Intent.EXTRA_MIME_TYPES, new String[]{"text/calendar", "application/ics", "text/plain", "application/octet-stream"});
                    else picker.setType("application/json");
                    startActivityForResult(picker, IMPORT_REQUEST);
                }
                catch (ActivityNotFoundException exception) { fileCallback.onReceiveValue(null); fileCallback = null; }
                return true;
            }
            @Override public void onProgressChanged(WebView view, int value) {
                progress.setProgress(value);
                progress.setVisibility(value == 100 ? View.GONE : View.VISIBLE);
            }
        });
        web.setWebViewClient(new WebViewClient() {
            @Override public boolean shouldOverrideUrlLoading(WebView view, WebResourceRequest request) {
                Uri uri = request.getUrl();
                if ("https".equals(uri.getScheme()) && "tasks-planner-two.vercel.app".equals(uri.getHost()) && (uri.getPort() == -1 || uri.getPort() == 443)) return false;
                if ("https".equals(uri.getScheme()) || "http".equals(uri.getScheme())) {
                    try { startActivity(new Intent(Intent.ACTION_VIEW, uri)); }
                    catch (ActivityNotFoundException exception) { Toast.makeText(MainActivity.this, "No se encontró una aplicación para abrir el enlace.", Toast.LENGTH_LONG).show(); }
                }
                return true;
            }
            @Override public void onReceivedError(WebView view, WebResourceRequest request, WebResourceError error) {
                if (request.isForMainFrame()) showConnectionError();
            }
            @Override public void onReceivedHttpError(WebView view, WebResourceRequest request, WebResourceResponse response) {
                if (request.isForMainFrame() && response.getStatusCode() >= 400) showConnectionError();
            }
        });
        content.addView(web, new FrameLayout.LayoutParams(-1, -1));
        errorPanel = new LinearLayout(this);
        errorPanel.setOrientation(LinearLayout.VERTICAL);
        errorPanel.setGravity(Gravity.CENTER);
        errorPanel.setPadding(dp(28), dp(28), dp(28), dp(28));
        errorPanel.setBackgroundColor(0xfff5f4ef);
        TextView errorTitle = new TextView(this);
        errorTitle.setText("Volvamos a conectar");
        errorTitle.setTextSize(24);
        errorTitle.setTextColor(0xff252c28);
        errorPanel.addView(errorTitle);
        TextView detail = new TextView(this);
        detail.setText("Revisa tu conexión a Internet. Tus tareas siguen guardadas en tu cuenta.");
        detail.setTextSize(15);
        detail.setPadding(0, dp(16), 0, dp(20));
        errorPanel.addView(detail);
        Button retry = new Button(this);
        retry.setText("Reintentar");
        retry.setOnClickListener(v -> { errorPanel.setVisibility(View.GONE); web.loadUrl(HOME); });
        errorPanel.addView(retry);
        errorPanel.setVisibility(View.GONE);
        content.addView(errorPanel, new FrameLayout.LayoutParams(-1, -1));
        root.addView(content, new LinearLayout.LayoutParams(-1, 0, 1));
        setContentView(root);
        root.requestApplyInsets();
        web.loadUrl(getIntent().getBooleanExtra("planner_reminders", false) ? HOME + "?view=reminders" : HOME);
    }

    private void showConnectionError() { errorPanel.setVisibility(View.VISIBLE); progress.setVisibility(View.GONE); }

    private void alarm() {
        if (Build.VERSION.SDK_INT >= 33 && checkSelfPermission("android.permission.POST_NOTIFICATIONS") != PackageManager.PERMISSION_GRANTED) {
            requestPermissions(new String[]{"android.permission.POST_NOTIFICATIONS"}, NOTIFICATION_REQUEST);
            return;
        }
        AlarmManager manager = (AlarmManager) getSystemService(ALARM_SERVICE);
        if (Build.VERSION.SDK_INT >= 31 && !manager.canScheduleExactAlarms()) {
            new AlertDialog.Builder(this).setTitle("Permitir alarmas exactas")
                .setMessage("Activa el permiso para que el despertador suene a la hora elegida. Después vuelve a pulsar Despertador.")
                .setPositiveButton("Abrir ajustes", (dialog, which) -> startActivity(new Intent(Settings.ACTION_REQUEST_SCHEDULE_EXACT_ALARM, Uri.parse("package:" + getPackageName()))))
                .setNegativeButton("Cancelar", null).show();
            return;
        }
        Calendar current = Calendar.getInstance();
        new TimePickerDialog(this, (view, hour, minute) -> {
            Calendar next = Calendar.getInstance();
            next.set(Calendar.HOUR_OF_DAY, hour); next.set(Calendar.MINUTE, minute);
            next.set(Calendar.SECOND, 0); next.set(Calendar.MILLISECOND, 0);
            if (next.getTimeInMillis() <= System.currentTimeMillis()) next.add(Calendar.DATE, 1);
            try {
                AlarmReceiver.schedule(this, next.getTimeInMillis());
                Toast.makeText(this, String.format("Alarma única programada para las %02d:%02d", hour, minute), Toast.LENGTH_LONG).show();
            } catch (SecurityException exception) { Toast.makeText(this, "Revisa el permiso de alarmas en los ajustes del teléfono.", Toast.LENGTH_LONG).show(); }
        }, current.get(Calendar.HOUR_OF_DAY), current.get(Calendar.MINUTE), true).show();
    }

    @Override public void onRequestPermissionsResult(int code, String[] permissions, int[] results) {
        super.onRequestPermissionsResult(code, permissions, results);
        if (code == REMINDERS_PERMISSION) { Toast.makeText(this, results.length > 0 && results[0] == PackageManager.PERMISSION_GRANTED ? "Avisos habilitados para eventos y tareas." : "Puedes activar las notificaciones desde Ajustes de Android.", Toast.LENGTH_LONG).show(); return; }
        if (code == NOTIFICATION_REQUEST && results.length > 0 && results[0] == PackageManager.PERMISSION_GRANTED) alarm();
        else if (code == NOTIFICATION_REQUEST) Toast.makeText(this, "Permite las notificaciones para utilizar el despertador.", Toast.LENGTH_LONG).show();
    }
    @Override protected void onActivityResult(int request, int result, Intent data) {
        super.onActivityResult(request, result, data);
        if (request == IMPORT_REQUEST && fileCallback != null) {
            Uri selected = result == RESULT_OK && data != null ? data.getData() : null;
            boolean allowed = selected != null && "content".equals(selected.getScheme()) && !getPackageName().equals(selected.getAuthority());
            fileCallback.onReceiveValue(allowed ? new Uri[]{selected} : null);
            fileCallback = null;
        }
        if (request == EXPORT_REQUEST) {
            if (result == RESULT_OK && data != null && data.getData() != null && pendingExport != null) {
                try (OutputStream output = getContentResolver().openOutputStream(data.getData())) {
                    if (output == null) throw new java.io.IOException();
                    output.write(pendingExport);
                    Toast.makeText(this, "Archivo guardado.", Toast.LENGTH_LONG).show();
                } catch (Exception exception) { Toast.makeText(this, "No se pudo guardar el archivo.", Toast.LENGTH_LONG).show(); }
            }
            pendingExport = null;
        }
    }
    @Override protected void onNewIntent(Intent intent) {
        super.onNewIntent(intent); setIntent(intent);
        if (intent.getBooleanExtra("planner_reminders", false)) web.loadUrl(HOME + "?view=reminders");
    }

    @Override public void onBackPressed() { if (web.canGoBack()) web.goBack(); else super.onBackPressed(); }
    @Override protected void onPause() { web.onPause(); web.pauseTimers(); super.onPause(); }
    @Override protected void onResume() { super.onResume(); if (web != null) { web.onResume(); web.resumeTimers(); } }
    @Override protected void onDestroy() { if (fileCallback != null) { fileCallback.onReceiveValue(null); fileCallback = null; } pendingExport = null; if (web != null) web.destroy(); super.onDestroy(); }
}
