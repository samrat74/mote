package uk.mote.remote

import android.content.BroadcastReceiver
import android.content.ComponentName
import android.content.Context
import android.content.Intent
import android.content.IntentFilter
import android.media.AudioManager
import android.media.MediaMetadata
import android.media.session.MediaController
import android.media.session.MediaSessionManager
import android.media.session.PlaybackState
import android.os.Handler
import android.os.Looper
import android.os.SystemClock
import mote.protocol.Command
import mote.protocol.MoteProtocol

/**
 * Watches the phone's active media session (Spotify or any other player) and:
 *  - gives the Now Playing frame to [sendFrame] on every change, and every 10 s while playing;
 *  - runs commands and volume changes that come from Mote.
 */
class MediaBridge(
    private val ctx: Context,
    private val sendFrame: (ByteArray) -> Unit,
    private val sendVolume: (Int) -> Unit,
) {
    private val main = Handler(Looper.getMainLooper())
    private val sm = ctx.getSystemService(Context.MEDIA_SESSION_SERVICE) as MediaSessionManager
    private val audio = ctx.getSystemService(Context.AUDIO_SERVICE) as AudioManager
    private val listener = ComponentName(ctx, MediaListener::class.java)
    private var controller: MediaController? = null
    private var lastVolume = -1

    private val sessionsChanged = MediaSessionManager.OnActiveSessionsChangedListener { pick(it) }

    private val controllerCb = object : MediaController.Callback() {
        override fun onMetadataChanged(metadata: MediaMetadata?) = push()
        override fun onPlaybackStateChanged(state: PlaybackState?) = push()
        override fun onSessionDestroyed() = pick(safeSessions())
    }

    private val positionTick = object : Runnable {
        override fun run() {
            if (controller?.playbackState?.state == PlaybackState.STATE_PLAYING) push()
            main.postDelayed(this, 10_000)
        }
    }

    private val volumeReceiver = object : BroadcastReceiver() {
        override fun onReceive(c: Context?, i: Intent?) = pushVolume()
    }

    fun start() {
        try {
            sm.addOnActiveSessionsChangedListener(sessionsChanged, listener, main)
        } catch (e: SecurityException) {
            RemoteState.setNowPlaying("Notification access is off")
            return
        }
        pick(safeSessions())
        main.postDelayed(positionTick, 10_000)
        ctx.registerReceiver(volumeReceiver, IntentFilter("android.media.VOLUME_CHANGED_ACTION"))
    }

    fun stop() {
        main.removeCallbacksAndMessages(null)
        runCatching { sm.removeOnActiveSessionsChangedListener(sessionsChanged) }
        runCatching { ctx.unregisterReceiver(volumeReceiver) }
        controller?.unregisterCallback(controllerCb)
        controller = null
    }

    /** Called when the link is ready: send the current state at once. */
    fun onLinkReady() { lastVolume = -1; push(); pushVolume() }

    private fun safeSessions(): List<MediaController> =
        try { sm.getActiveSessions(listener) } catch (e: SecurityException) { emptyList() }

    private fun pick(list: List<MediaController>?) {
        val c = list.orEmpty().filter { it.packageName != ctx.packageName }
            .let { l -> l.firstOrNull { it.playbackState?.state == PlaybackState.STATE_PLAYING } ?: l.firstOrNull() }
        if (c?.sessionToken != controller?.sessionToken) {
            controller?.unregisterCallback(controllerCb)
            controller = c
            c?.registerCallback(controllerCb, main)
        }
        push()
    }

    private fun push() {
        val c = controller
        val md = c?.metadata
        val ps = c?.playbackState
        val playing = ps?.state == PlaybackState.STATE_PLAYING
        val title = md?.getString(MediaMetadata.METADATA_KEY_TITLE).orEmpty()
        val artist = md?.getString(MediaMetadata.METADATA_KEY_ARTIST)
            ?: md?.getString(MediaMetadata.METADATA_KEY_ALBUM_ARTIST).orEmpty()
        val album = md?.getString(MediaMetadata.METADATA_KEY_ALBUM).orEmpty()
        val durS = ((md?.getLong(MediaMetadata.METADATA_KEY_DURATION) ?: 0L).coerceAtLeast(0) / 1000).toInt()
        var posMs = ps?.position ?: 0L
        if (playing && ps != null) {
            posMs += ((SystemClock.elapsedRealtime() - ps.lastPositionUpdateTime) * ps.playbackSpeed).toLong()
        }
        val posS = (posMs.coerceAtLeast(0) / 1000).toInt().let { if (durS > 0) minOf(it, durS) else it }
        RemoteState.setNowPlaying(if (title.isEmpty()) "Nothing playing" else "$title - $artist")
        sendFrame(MoteProtocol.encodeNowPlaying(title, artist, album, durS, posS, playing))
    }

    private fun pushVolume() {
        val max = audio.getStreamMaxVolume(AudioManager.STREAM_MUSIC)
        val pct = MoteProtocol.toPercent(audio.getStreamVolume(AudioManager.STREAM_MUSIC), max)
        if (pct != lastVolume) { lastVolume = pct; sendVolume(pct) }
    }

    /** Command from Mote (notify on the Command characteristic). */
    fun onCommand(cmd: Command) {
        main.post {
            val tc = controller?.transportControls
            when (cmd) {
                Command.PLAY_PAUSE ->
                    if (controller?.playbackState?.state == PlaybackState.STATE_PLAYING) tc?.pause() else tc?.play()
                Command.NEXT -> tc?.skipToNext()
                Command.PREVIOUS -> tc?.skipToPrevious()
                Command.VOLUME_UP -> audio.adjustStreamVolume(AudioManager.STREAM_MUSIC, AudioManager.ADJUST_RAISE, 0)
                Command.VOLUME_DOWN -> audio.adjustStreamVolume(AudioManager.STREAM_MUSIC, AudioManager.ADJUST_LOWER, 0)
                Command.LIKE -> Unit // later
            }
            if (cmd == Command.VOLUME_UP || cmd == Command.VOLUME_DOWN) pushVolume()
        }
    }

    /** Volume from Mote (0-100). */
    fun onVolume(percent: Int) {
        main.post {
            val max = audio.getStreamMaxVolume(AudioManager.STREAM_MUSIC)
            lastVolume = percent
            audio.setStreamVolume(AudioManager.STREAM_MUSIC, MoteProtocol.toIndex(percent, max), 0)
        }
    }
}
