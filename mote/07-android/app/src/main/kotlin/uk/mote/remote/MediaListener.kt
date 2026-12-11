package uk.mote.remote

import android.service.notification.NotificationListenerService

/** Empty on purpose. Notification access is the permission that lets [MediaBridge] read media sessions. */
class MediaListener : NotificationListenerService()
