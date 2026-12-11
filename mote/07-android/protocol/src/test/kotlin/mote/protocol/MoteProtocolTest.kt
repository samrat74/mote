package mote.protocol

import kotlin.test.*

class MoteProtocolTest {
    @Test fun uuidsMatchSpec() {
        assertEquals("4d4f5445-0001-4b8c-8c3b-602e6e0a0ef2", MoteProtocol.SERVICE.toString())
        assertEquals("4d4f5445-0006-4b8c-8c3b-602e6e0a0ef2", MoteProtocol.PROTOCOL_VERSION.toString())
        // first 4 bytes spell "MOTE"
        assertEquals("MOTE", String(byteArrayOf(0x4d, 0x4f, 0x54, 0x45)))
    }

    @Test fun nowPlayingRoundTrip() {
        val b = MoteProtocol.encodeNowPlaying("Song", "Artist", "Album", 215, 12, true)
        assertEquals("Song\u001FArtist\u001FAlbum\u001F215\u001F12\u001F1", String(b))
        assertEquals(NowPlaying("Song", "Artist", "Album", 215, 12, true), MoteProtocol.decodeNowPlaying(b))
    }

    @Test fun nowPlayingEmptyFieldsKeepSixFields() {
        val b = MoteProtocol.encodeNowPlaying("", "", "", 0, 0, false)
        assertEquals(6, String(b).split('\u001F').size)
        assertNotNull(MoteProtocol.decodeNowPlaying(b))
    }

    @Test fun nowPlayingNeverAbove244Bytes() {
        val long = "é".repeat(500) // 2 bytes each
        val b = MoteProtocol.encodeNowPlaying(long, long, long, 99999, 99999, true)
        assertTrue(b.size <= 244, "size ${b.size}")
        assertNotNull(MoteProtocol.decodeNowPlaying(b))
    }

    @Test fun nowPlayingTitleKeptWhenAlbumIsLong() {
        val b = MoteProtocol.encodeNowPlaying("My Title", "Me", "x".repeat(1000), 1, 1, true)
        val np = MoteProtocol.decodeNowPlaying(b)!!
        assertEquals("My Title", np.title)
        assertEquals("Me", np.artist)
    }

    @Test fun separatorInTextIsRemoved() {
        val b = MoteProtocol.encodeNowPlaying("A\u001FB\nC", "x", "y", 1, 1, false)
        val np = MoteProtocol.decodeNowPlaying(b)!!
        assertEquals("A B C", np.title)
    }

    @Test fun truncateDoesNotSplitCharacters() {
        val s = "a😀b" // 1 + 4 + 1 bytes
        assertEquals("a", MoteProtocol.truncateUtf8(s, 4))
        assertEquals("a😀", MoteProtocol.truncateUtf8(s, 5))
        assertEquals("", MoteProtocol.truncateUtf8(s, 0))
        val cut = MoteProtocol.truncateUtf8("日本語".repeat(100), 100).toByteArray()
        assertEquals(99, cut.size)
    }

    @Test fun negativeTimesBecomeZero() {
        val np = MoteProtocol.decodeNowPlaying(MoteProtocol.encodeNowPlaying("t", "a", "b", -1, -5, true))!!
        assertEquals(0, np.durationS); assertEquals(0, np.positionS)
    }

    @Test fun decodeRejectsBadFrames() {
        assertNull(MoteProtocol.decodeNowPlaying("a\u001Fb".toByteArray()))
        assertNull(MoteProtocol.decodeNowPlaying("a\u001Fb\u001Fc\u001Fx\u001F1\u001F1".toByteArray()))
        assertNull(MoteProtocol.decodeNowPlaying("a\u001Fb\u001Fc\u001F1\u001F1\u001F2".toByteArray()))
        assertNull(MoteProtocol.decodeNowPlaying(ByteArray(245)))
    }

    @Test fun clockLittleEndian() {
        val b = MoteProtocol.encodeClock(0x0102030405060708L, 60)
        assertEquals(10, b.size)
        assertContentEquals(byteArrayOf(8, 7, 6, 5, 4, 3, 2, 1, 60, 0), b)
        assertEquals(0x0102030405060708L to 60, MoteProtocol.decodeClock(b))
    }

    @Test fun clockNegativeOffset() {
        val b = MoteProtocol.encodeClock(1_800_000_000L, -300)
        assertEquals(1_800_000_000L to -300, MoteProtocol.decodeClock(b))
        assertNull(MoteProtocol.decodeClock(ByteArray(9)))
    }

    @Test fun volume() {
        assertContentEquals(byteArrayOf(100), MoteProtocol.encodeVolume(250))
        assertContentEquals(byteArrayOf(0), MoteProtocol.encodeVolume(-3))
        assertEquals(42, MoteProtocol.decodeVolume(byteArrayOf(42)))
        assertNull(MoteProtocol.decodeVolume(byteArrayOf(101)))
        assertNull(MoteProtocol.decodeVolume(byteArrayOf()))
        assertEquals(100, MoteProtocol.toPercent(15, 15))
        assertEquals(8, MoteProtocol.toIndex(50, 15))
        assertEquals(0, MoteProtocol.toPercent(5, 0))
    }

    @Test fun commands() {
        assertEquals(Command.PLAY_PAUSE, Command.fromBytes(byteArrayOf(1)))
        assertEquals(Command.VOLUME_DOWN, Command.fromBytes(byteArrayOf(5)))
        assertEquals(Command.LIKE, Command.fromBytes(byteArrayOf(6)))
        assertNull(Command.fromBytes(byteArrayOf(99)))
        assertNull(Command.fromBytes(byteArrayOf()))
        assertNull(Command.fromBytes(byteArrayOf(0)))
    }

    @Test fun versionCheck() {
        assertTrue(MoteProtocol.versionOk(byteArrayOf(1)))
        assertFalse(MoteProtocol.versionOk(byteArrayOf(2)))
        assertFalse(MoteProtocol.versionOk(byteArrayOf()))
    }
}
