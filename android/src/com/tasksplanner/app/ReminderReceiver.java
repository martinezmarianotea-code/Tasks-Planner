package com.tasksplanner.app;

import android.app.AlarmManager;
import android.app.Notification;
import android.app.NotificationChannel;
import android.app.NotificationManager;
import android.app.PendingIntent;
import android.content.BroadcastReceiver;
import android.content.Context;
import android.content.Intent;
import android.content.SharedPreferences;
import android.net.Uri;
import android.os.Build;
import org.json.JSONArray;
import org.json.JSONObject;

/** Local notifications only. No account tokens or network requests enter this receiver. */
public class ReminderReceiver extends BroadcastReceiver {
    private static PendingIntent pending(Context context, JSONObject record) throws Exception {
        Intent intent = new Intent(context, ReminderReceiver.class);
        intent.setData(Uri.parse("planner-reminder:" + Uri.encode(record.getString("id"))));
        intent.putExtra("id", record.getString("id"));
        intent.putExtra("title", record.getString("title"));
        return PendingIntent.getBroadcast(context, 0, intent, PendingIntent.FLAG_UPDATE_CURRENT | PendingIntent.FLAG_IMMUTABLE);
    }

    private static void schedule(Context context, JSONArray records) throws Exception {
        AlarmManager manager = (AlarmManager) context.getSystemService(Context.ALARM_SERVICE);
        long now = System.currentTimeMillis();
        for (int i = 0; i < records.length(); i++) {
            JSONObject record = records.getJSONObject(i);
            long at = record.getLong("at");
            if (at <= now || at > now + 36L * 86400000L) continue;
            PendingIntent operation = pending(context, record);
            try {
                if (Build.VERSION.SDK_INT < 31 || manager.canScheduleExactAlarms()) {
                    manager.setExactAndAllowWhileIdle(AlarmManager.RTC_WAKEUP, at, operation);
                } else {
                    manager.setAndAllowWhileIdle(AlarmManager.RTC_WAKEUP, at, operation);
                }
            } catch (SecurityException exception) {
                manager.setAndAllowWhileIdle(AlarmManager.RTC_WAKEUP, at, operation);
            }
        }
    }

    static void replace(Context context, JSONArray records) throws Exception {
        if (records.length() > 500) throw new IllegalArgumentException("Too many reminders");
        long now = System.currentTimeMillis();
        for (int i = 0; i < records.length(); i++) {
            JSONObject record = records.getJSONObject(i);
            if (record.getString("id").length() > 300 || record.getString("title").length() > 200 || record.getLong("at") > now + 36L * 86400000L) {
                throw new IllegalArgumentException("Invalid reminder");
            }
        }
        SharedPreferences storage = context.getSharedPreferences("planner-reminders", Context.MODE_PRIVATE);
        String serialized = records.toString();
        // Still clear delivered notifications on logout, even if the schedule is already empty.
        if (serialized.equals(storage.getString("items", "[]")) && records.length() > 0) return;
        JSONArray previous = new JSONArray(storage.getString("items", "[]"));
        AlarmManager manager = (AlarmManager) context.getSystemService(Context.ALARM_SERVICE);
        NotificationManager notifications = (NotificationManager) context.getSystemService(Context.NOTIFICATION_SERVICE);
        for (int i = 0; i < previous.length(); i++) {
            JSONObject record = previous.getJSONObject(i);
            manager.cancel(pending(context, record));
            notifications.cancel(record.getString("id"), 2);
        }
        storage.edit().putString("items", serialized).apply();
        schedule(context, records);
    }

    @Override public void onReceive(Context context, Intent intent) {
        try {
            if (Intent.ACTION_BOOT_COMPLETED.equals(intent.getAction())) {
                JSONArray records = new JSONArray(context.getSharedPreferences("planner-reminders", Context.MODE_PRIVATE).getString("items", "[]"));
                schedule(context, records);
                return;
            }
            String id = intent.getStringExtra("id"), title = intent.getStringExtra("title");
            if (id == null || title == null) return;
            NotificationManager manager = (NotificationManager) context.getSystemService(Context.NOTIFICATION_SERVICE);
            manager.createNotificationChannel(new NotificationChannel("planner-events", "Eventos y tareas", NotificationManager.IMPORTANCE_HIGH));
            Intent open = new Intent(context, MainActivity.class).putExtra("planner_reminders", true);
            open.setData(Uri.parse("planner-open:" + Uri.encode(id)));
            open.addFlags(Intent.FLAG_ACTIVITY_SINGLE_TOP | Intent.FLAG_ACTIVITY_CLEAR_TOP);
            PendingIntent content = PendingIntent.getActivity(context, 0, open, PendingIntent.FLAG_UPDATE_CURRENT | PendingIntent.FLAG_IMMUTABLE);
            Notification notification = new Notification.Builder(context, "planner-events")
                .setSmallIcon(android.R.drawable.ic_popup_reminder)
                .setContentTitle("Recordatorio")
                .setContentText(title)
                .setStyle(new Notification.BigTextStyle().bigText(title))
                .setCategory(Notification.CATEGORY_REMINDER)
                .setVisibility(Notification.VISIBILITY_PRIVATE)
                .setContentIntent(content)
                .setAutoCancel(true).build();
            manager.notify(id, 2, notification);
        } catch (Exception exception) {
            // No account information or reminder text is written to logs.
        }
    }
}
