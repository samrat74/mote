package uk.mote.remote

/** Status shown on the main screen. Simple callback, no extra libraries. */
object RemoteState {
    enum class Link { STOPPED, SCANNING, CONNECTING, PAIRING, READY, WRONG_VERSION }

    @Volatile var link: Link = Link.STOPPED
        private set
    @Volatile var nowPlaying: String = ""
        private set
    @Volatile var onChange: (() -> Unit)? = null

    fun setLink(l: Link) { link = l; onChange?.invoke() }
    fun setNowPlaying(s: String) { nowPlaying = s; onChange?.invoke() }
}
