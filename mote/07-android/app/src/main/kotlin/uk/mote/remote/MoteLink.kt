package uk.mote.remote

import android.annotation.SuppressLint
import android.bluetooth.*
import android.bluetooth.le.*
import android.content.BroadcastReceiver
import android.content.Context
import android.content.Intent
import android.content.IntentFilter
import android.os.Build
import android.os.Handler
import android.os.Looper
import android.os.ParcelUuid
import mote.protocol.Command
import mote.protocol.MoteProtocol
import java.util.TimeZone

/**
 * BLE central for the Mote Remote GATT service (docs/ble-remote.md, protocol version 1).
 * Steps: scan -> connect -> bond -> discover -> check version -> subscribe Command + Volume ->
 * write Clock -> READY. Then [writeNowPlaying] and [writeVolume] send data to Mote.
 * Permissions BLUETOOTH_SCAN and BLUETOOTH_CONNECT must be granted before [start].
 */
@SuppressLint("MissingPermission")
class MoteLink(
    private val ctx: Context,
    private val onReady: () -> Unit,
    private val onCommand: (Command) -> Unit,
    private val onVolume: (Int) -> Unit,
) {
    private val main = Handler(Looper.getMainLooper())
    private val prefs = ctx.getSharedPreferences("mote", Context.MODE_PRIVATE)
    private val adapter = (ctx.getSystemService(Context.BLUETOOTH_SERVICE) as BluetoothManager).adapter

    private var running = false
    private var gatt: BluetoothGatt? = null
    private var scanner: BluetoothLeScanner? = null
    private var ready = false
    private var retryMs = 2_000L

    // GATT allows one operation at a time.
    private val queue = ArrayDeque<() -> Boolean>()
    private var busy = false
    private var pendingFrame: ByteArray? = null     // newest Now Playing frame (older ones are dropped)
    private var pendingVolume: Int? = null

    // ---- public ----

    fun start() {
        if (running) return
        running = true
        ctx.registerReceiver(bondReceiver, IntentFilter(BluetoothDevice.ACTION_BOND_STATE_CHANGED))
        connectOrScan()
    }

    fun stop() {
        running = false
        runCatching { ctx.unregisterReceiver(bondReceiver) }
        main.removeCallbacksAndMessages(null)
        stopScan()
        closeGatt()
        RemoteState.setLink(RemoteState.Link.STOPPED)
    }

    /** Forget the saved Mote address. The user must also remove the pairing in Android Bluetooth settings. */
    fun forget() { prefs.edit().remove("addr").apply() }

    fun writeNowPlaying(frame: ByteArray) { pendingFrame = frame; main.post { pump() } }
    fun writeVolume(percent: Int) { pendingVolume = percent; main.post { pump() } }

    // ---- connect ----

    private fun connectOrScan() {
        if (!running) return
        val addr = prefs.getString("addr", null)
        if (addr != null && BluetoothAdapter.checkBluetoothAddress(addr)) {
            RemoteState.setLink(RemoteState.Link.CONNECTING)
            // autoConnect = true: Android connects when Mote starts to advertise (Mote advertises
            // only after "Phone remote" is on in its Settings, and stops after 60 s).
            connect(adapter.getRemoteDevice(addr), true)
        } else {
            startScan()
        }
    }

    private fun startScan() {
        RemoteState.setLink(RemoteState.Link.SCANNING)
        scanner = adapter.bluetoothLeScanner
        val filter = ScanFilter.Builder().setServiceUuid(ParcelUuid(MoteProtocol.SERVICE)).build()
        val settings = ScanSettings.Builder().setScanMode(ScanSettings.SCAN_MODE_LOW_LATENCY).build()
        scanner?.startScan(listOf(filter), settings, scanCb)
        main.postDelayed({ if (running && gatt == null) { stopScan(); scheduleRetry() } }, 30_000)
    }

    private fun stopScan() { runCatching { scanner?.stopScan(scanCb) }; scanner = null }

    private val scanCb = object : ScanCallback() {
        override fun onScanResult(callbackType: Int, result: ScanResult) {
            if (gatt != null) return
            stopScan()
            RemoteState.setLink(RemoteState.Link.CONNECTING)
            connect(result.device, false)
        }
        override fun onScanFailed(errorCode: Int) { scheduleRetry() }
    }

    private fun connect(dev: BluetoothDevice, auto: Boolean) {
        closeGatt()
        gatt = dev.connectGatt(ctx, auto, gattCb, BluetoothDevice.TRANSPORT_LE)
    }

    private fun closeGatt() {
        ready = false; busy = false; queue.clear()
        gatt?.close(); gatt = null
    }

    private fun scheduleRetry() {
        if (!running) return
        closeGatt()
        RemoteState.setLink(RemoteState.Link.CONNECTING)
        main.postDelayed({ connectOrScan() }, retryMs)
        retryMs = minOf(retryMs * 2, 60_000)
    }

    // ---- bonding ----

    private val bondReceiver = object : BroadcastReceiver() {
        override fun onReceive(c: Context?, i: Intent?) {
            val dev = i?.getParcelableExtra<BluetoothDevice>(BluetoothDevice.EXTRA_DEVICE) ?: return
            if (dev.address != gatt?.device?.address) return
            when (i.getIntExtra(BluetoothDevice.EXTRA_BOND_STATE, -1)) {
                BluetoothDevice.BOND_BONDED -> { gatt?.discoverServices() }
                BluetoothDevice.BOND_NONE -> { if (RemoteState.link == RemoteState.Link.PAIRING) scheduleRetry() }
            }
        }
    }

    // ---- GATT ----

    private val gattCb = object : BluetoothGattCallback() {
        override fun onConnectionStateChange(g: BluetoothGatt, status: Int, newState: Int) {
            main.post {
                if (g !== gatt) return@post
                if (newState == BluetoothProfile.STATE_CONNECTED) {
                    prefs.edit().putString("addr", g.device.address).apply()
                    g.requestMtu(247) // 244-byte Now Playing frame + 3 bytes header
                } else {
                    scheduleRetry()
                }
            }
        }

        override fun onMtuChanged(g: BluetoothGatt, mtu: Int, status: Int) {
            main.post {
                if (g !== gatt) return@post
                if (g.device.bondState == BluetoothDevice.BOND_NONE) {
                    // Mote needs an encrypted link. Android shows the 6-digit number. Compare with Mote.
                    RemoteState.setLink(RemoteState.Link.PAIRING)
                    g.device.createBond()
                } else {
                    g.discoverServices()
                }
            }
        }

        override fun onServicesDiscovered(g: BluetoothGatt, status: Int) {
            main.post {
                if (g !== gatt) return@post
                val svc = g.getService(MoteProtocol.SERVICE)
                if (status != BluetoothGatt.GATT_SUCCESS || svc == null) { scheduleRetry(); return@post }
                RemoteState.setLink(RemoteState.Link.CONNECTING)
                queue.clear()
                // 1. version first
                queue += { g.readCharacteristic(svc.getCharacteristic(MoteProtocol.PROTOCOL_VERSION)) }
                busy = false
                next()
            }
        }

        private fun afterVersion(g: BluetoothGatt, value: ByteArray) {
            if (!MoteProtocol.versionOk(value)) {
                RemoteState.setLink(RemoteState.Link.WRONG_VERSION)
                running = false
                g.disconnect()
                return
            }
            val svc = g.getService(MoteProtocol.SERVICE)!!
            queue += { subscribe(g, svc.getCharacteristic(MoteProtocol.COMMAND)) }
            queue += { subscribe(g, svc.getCharacteristic(MoteProtocol.VOLUME)) }
            queue += {
                val tz = TimeZone.getDefault()
                val now = System.currentTimeMillis()
                write(g, svc.getCharacteristic(MoteProtocol.CLOCK),
                    MoteProtocol.encodeClock(now / 1000, tz.getOffset(now) / 60_000),
                    BluetoothGattCharacteristic.WRITE_TYPE_DEFAULT)
            }
            queue += { ready = true; retryMs = 2_000; RemoteState.setLink(RemoteState.Link.READY); onReady(); false }
        }

        override fun onCharacteristicRead(g: BluetoothGatt, c: BluetoothGattCharacteristic, value: ByteArray, status: Int) {
            main.post {
                if (g !== gatt) return@post
                busy = false
                if (status != BluetoothGatt.GATT_SUCCESS) { scheduleRetry(); return@post }
                if (c.uuid == MoteProtocol.PROTOCOL_VERSION) afterVersion(g, value)
                if (c.uuid == MoteProtocol.VOLUME) MoteProtocol.decodeVolume(value)?.let(onVolume)
                next()
            }
        }
        @Deprecated("API 32 and below")
        override fun onCharacteristicRead(g: BluetoothGatt, c: BluetoothGattCharacteristic, status: Int) {
            if (Build.VERSION.SDK_INT < 33) onCharacteristicRead(g, c, c.value ?: ByteArray(0), status)
        }

        override fun onCharacteristicWrite(g: BluetoothGatt, c: BluetoothGattCharacteristic, status: Int) {
            main.post { if (g === gatt) { busy = false; next() } }
        }

        override fun onDescriptorWrite(g: BluetoothGatt, d: BluetoothGattDescriptor, status: Int) {
            main.post { if (g === gatt) { busy = false; next() } }
        }

        override fun onCharacteristicChanged(g: BluetoothGatt, c: BluetoothGattCharacteristic, value: ByteArray) {
            main.post {
                when (c.uuid) {
                    MoteProtocol.COMMAND -> Command.fromBytes(value)?.let(onCommand)
                    MoteProtocol.VOLUME -> MoteProtocol.decodeVolume(value)?.let(onVolume)
                }
            }
        }
        @Deprecated("API 32 and below")
        override fun onCharacteristicChanged(g: BluetoothGatt, c: BluetoothGattCharacteristic) {
            if (Build.VERSION.SDK_INT < 33) onCharacteristicChanged(g, c, c.value ?: ByteArray(0))
        }
    }

    // ---- operation queue ----

    /** Run the next queued operation. An operation returns true if it started a GATT call. */
    private fun next() {
        while (!busy && queue.isNotEmpty()) {
            busy = queue.removeFirst().invoke()
        }
        if (!busy) pump()
    }

    /** Send the newest Now Playing frame and volume when the link is free. */
    private fun pump() {
        val g = gatt ?: return
        if (!ready || busy) return
        val svc = g.getService(MoteProtocol.SERVICE) ?: return
        pendingFrame?.let { f ->
            pendingFrame = null
            busy = write(g, svc.getCharacteristic(MoteProtocol.NOW_PLAYING), f,
                BluetoothGattCharacteristic.WRITE_TYPE_NO_RESPONSE)
            if (busy) return
        }
        pendingVolume?.let { v ->
            pendingVolume = null
            busy = write(g, svc.getCharacteristic(MoteProtocol.VOLUME), MoteProtocol.encodeVolume(v),
                BluetoothGattCharacteristic.WRITE_TYPE_DEFAULT)
        }
    }

    private fun subscribe(g: BluetoothGatt, c: BluetoothGattCharacteristic): Boolean {
        g.setCharacteristicNotification(c, true)
        val d = c.getDescriptor(MoteProtocol.CCCD) ?: return false
        return if (Build.VERSION.SDK_INT >= 33) {
            g.writeDescriptor(d, BluetoothGattDescriptor.ENABLE_NOTIFICATION_VALUE) == BluetoothStatusCodes.SUCCESS
        } else {
            @Suppress("DEPRECATION") run {
                d.value = BluetoothGattDescriptor.ENABLE_NOTIFICATION_VALUE
                g.writeDescriptor(d)
            }
        }
    }

    private fun write(g: BluetoothGatt, c: BluetoothGattCharacteristic, v: ByteArray, type: Int): Boolean =
        if (Build.VERSION.SDK_INT >= 33) {
            g.writeCharacteristic(c, v, type) == BluetoothStatusCodes.SUCCESS
        } else {
            @Suppress("DEPRECATION") run {
                c.writeType = type
                c.value = v
                g.writeCharacteristic(c)
            }
        }
}
