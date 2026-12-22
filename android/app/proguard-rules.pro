# Keep Android entry points (Activity, AccessibilityService, NotificationListenerService)
-keep class id.deepfocus.mobile.MainActivity { *; }
-keep class id.deepfocus.mobile.service.FeedWatchService { *; }
-keep class id.deepfocus.mobile.service.NotificationGateService { *; }

# Keep Kotlin metadata needed for Compose / enums
-keepclassmembers enum id.deepfocus.mobile.domain.FocusMode { *; }
-dontwarn org.json.**
