package uk.mote.remote

import android.app.Notification
import android.app.NotificationChannel
import android.app.NotificationManager
import android.app.PendingIntent
import android.app.Service
import android.content.Intent
import android.content.pm.ServiceInfo
import android.os.Build
import android.os.IBinder

/** Foreground service: keeps the BLE link and the media bridge alive when the screen is off. */
class RemoteService : Service() {
    private var link: MoteLink? = null
    private var bridge: MediaBridge? = null

    override fun onBind(intent: Intent?): IBinder? = null

    override fun onStartCommand(intent: Intent?, flags: Int, startId: Int): Int {
        if (intent?.action == ACTION_STOP) { stopSelf(); return START_NOT_STICKY }
        startForegroundCompat()
        if (link == null) {
            lateinit var b: MediaBridge
            val l = MoteLink(
                this,
                onReady = { b.onLinkReady() },
                onCommand = { b.onCommand(it) },
                onVolume = { b.onVolume(it) },
            )
            b = MediaBridge(this, sendFrame = { l.writeNowPlaying(it) }, sendVolume = { l.writeVolume(it) })
            link = l; bridge = b
            l.start()
            b.start()
        }
        return START_STICKY
    }

    override fun onDestroy() {
        bridge?.stop(); link?.stop()
        bridge = null; link = null
        super.onDestroy()
    }

    private fun startForegroundCompat() {
        val nm = getSystemService(NotificationManager::class.java)!!
        nm.createNotificationChannel(NotificationChannel(CH, "Mote link", NotificationManager.IMPORTANCE_LOW))
        val open = PendingIntent.getActivity(this, 0, Intent(this, MainActivity::class.java), PendingIntent.FLAG_IMMUTABLE)
        val n = Notification.Builder(this, CH)
            .setContentTitle("Mote Remote")
            .setContentText("Link to Mote is on")
            .setSmallIcon(android.R.drawable.ic_media_play)
            .setContentIntent(open)
            .setOngoing(true)
            .build()
        if (Build.VERSION.SDK_INT >= 29) {
            startForeground(1, n, ServiceInfo.FOREGROUND_SERVICE_TYPE_CONNECTED_DEVICE)
        } else {
            startForeground(1, n)
        }
    }

    companion object {
        const val ACTION_STOP = "uk.mote.remote.STOP"
        private const val CH = "mote_link"
    }
}
