package mote.protocol

import java.nio.ByteBuffer
import java.nio.ByteOrder
import java.util.UUID

/** Wire format of the Mote GATT service. Source: 03-firmware/docs/ble-remote.md (protocol version 1). */
object MoteProtocol {
    const val VERSION = 1
    const val MAX_NOW_PLAYING_BYTES = 244
    const val FIELD_SEP = '\u001F'

    private fun uuid(xxxx: String) = UUID.fromString("4d4f5445-$xxxx-4b8c-8c3b-602e6e0a0ef2")
    val SERVICE: UUID = uuid("0001")
    val NOW_PLAYING: UUID = uuid("0002")
    val COMMAND: UUID = uuid("0003")
    val VOLUME: UUID = uuid("0004")
    val CLOCK: UUID = uuid("0005")
    val PROTOCOL_VERSION: UUID = uuid("0006")
    val CCCD: UUID = UUID.fromString("00002902-0000-1000-8000-00805f9b34fb")

    /** Cut [s] to at most [maxBytes] UTF-8 bytes, never inside a character. */
    fun truncateUtf8(s: String, maxBytes: Int): String {
        if (maxBytes <= 0) return ""
        var bytes = 0
        var i = 0
        while (i < s.length) {
            val cp = s.codePointAt(i)
            val n = when {
                cp < 0x80 -> 1
                cp < 0x800 -> 2
                cp < 0x10000 -> 3
                else -> 4
            }
            if (bytes + n > maxBytes) break
            bytes += n
            i += Character.charCount(cp)
        }
        return s.substring(0, i)
    }

    /** Remove the separator and control characters from text, so a field can not break the frame. */
    fun clean(s: String): String =
        s.map { if (it.code < 0x20 || it == '\u007F') ' ' else it }.joinToString("").trim()

    /**
     * Now Playing frame: title, artist, album, duration_s, position_s, playing joined by 0x1F.
     * Total length is at most [MAX_NOW_PLAYING_BYTES]. Long text is cut: album first, then artist, then title.
     */
    fun encodeNowPlaying(
        title: String, artist: String, album: String,
        durationS: Int, positionS: Int, playing: Boolean,
    ): ByteArray {
        val dur = durationS.coerceAtLeast(0).toString()
        val pos = positionS.coerceAtLeast(0).toString()
        val tail = "$FIELD_SEP$dur$FIELD_SEP$pos$FIELD_SEP${if (playing) 1 else 0}"
        // 3 text fields + 3 separators before the tail's own separators are counted in 'tail'.
        var budget = MAX_NOW_PLAYING_BYTES - tail.length - 2 // two separators between the text fields
        val t = truncateUtf8(clean(title), minOf(budget, 100)); budget -= t.toByteArray().size
        val a = truncateUtf8(clean(artist), minOf(budget, 70)); budget -= a.toByteArray().size
        val al = truncateUtf8(clean(album), budget.coerceAtLeast(0))
        return "$t$FIELD_SEP$a$FIELD_SEP$al$tail".toByteArray(Charsets.UTF_8)
    }

    /** Parse a Now Playing frame (used by tests and by a Mote simulator). Null if the frame is bad. */
    fun decodeNowPlaying(b: ByteArray): NowPlaying? {
        if (b.size > MAX_NOW_PLAYING_BYTES) return null
        val p = String(b, Charsets.UTF_8).split(FIELD_SEP)
        if (p.size != 6) return null
        val d = p[3].toIntOrNull() ?: return null
        val pos = p[4].toIntOrNull() ?: return null
        val pl = when (p[5]) { "1" -> true; "0" -> false; else -> return null }
        return NowPlaying(p[0], p[1], p[2], d, pos, pl)
    }

    /** Clock frame: int64 LE Unix seconds, then int16 LE time-zone offset in minutes. 10 bytes. */
    fun encodeClock(unixSeconds: Long, tzOffsetMinutes: Int): ByteArray =
        ByteBuffer.allocate(10).order(ByteOrder.LITTLE_ENDIAN)
            .putLong(unixSeconds).putShort(tzOffsetMinutes.toShort()).array()

    fun decodeClock(b: ByteArray): Pair<Long, Int>? {
        if (b.size != 10) return null
        val bb = ByteBuffer.wrap(b).order(ByteOrder.LITTLE_ENDIAN)
        return bb.long to bb.short.toInt()
    }

    fun encodeVolume(percent: Int): ByteArray = byteArrayOf(percent.coerceIn(0, 100).toByte())

    /** Null if the frame is empty or the value is above 100. */
    fun decodeVolume(b: ByteArray): Int? =
        if (b.size == 1 && (b[0].toInt() and 0xFF) <= 100) b[0].toInt() and 0xFF else null

    /** Volume (stream index) to percent, and back. */
    fun toPercent(index: Int, max: Int): Int = if (max <= 0) 0 else (index * 100 + max / 2) / max
    fun toIndex(percent: Int, max: Int): Int = ((percent.coerceIn(0, 100) * max + 50) / 100).coerceIn(0, max)

    /** The phone must check this first. Only version 1 is known. */
    fun versionOk(b: ByteArray): Boolean = b.size == 1 && b[0].toInt() == VERSION
}

data class NowPlaying(
    val title: String, val artist: String, val album: String,
    val durationS: Int, val positionS: Int, val playing: Boolean,
)

enum class Command(val code: Int) {
    PLAY_PAUSE(1), NEXT(2), PREVIOUS(3), VOLUME_UP(4), VOLUME_DOWN(5), LIKE(6);

    companion object {
        /** Unknown codes give null: the app ignores them (a newer Mote can add codes). */
        fun fromBytes(b: ByteArray): Command? =
            if (b.isEmpty()) null else entries.firstOrNull { it.code == (b[0].toInt() and 0xFF) }
    }
}
