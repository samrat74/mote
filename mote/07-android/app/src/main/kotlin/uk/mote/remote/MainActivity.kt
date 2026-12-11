package uk.mote.remote

import android.Manifest
import android.app.Activity
import android.bluetooth.BluetoothAdapter
import android.content.ComponentName
import android.content.Intent
import android.content.pm.PackageManager
import android.os.Build
import android.os.Bundle
import android.provider.Settings
import android.view.Gravity
import android.widget.Button
import android.widget.LinearLayout
import android.widget.TextView

/** One screen: allow, start, stop, status. Plain Android views (no extra libraries). */
class MainActivity : Activity() {
    private lateinit var status: TextView
    private lateinit var now: TextView

    override fun onCreate(savedInstanceState: Bundle?) {
        super.onCreate(savedInstanceState)
        val col = LinearLayout(this).apply {
            orientation = LinearLayout.VERTICAL
            setPadding(48, 96, 48, 48)
            gravity = Gravity.START
        }
        fun button(text: String, onClick: () -> Unit) = Button(this).apply {
            this.text = text; setOnClickListener { onClick() }; col.addView(this)
        }
        col.addView(TextView(this).apply { text = "Mote Remote"; textSize = 26f })
        status = TextView(this).apply { textSize = 18f; setPadding(0, 32, 0, 8) }.also { col.addView(it) }
        now = TextView(this).apply { textSize = 16f; setPadding(0, 0, 0, 32) }.also { col.addView(it) }
        button("1. Allow Bluetooth") { askPermissions() }
        button("2. Allow notification access") {
            startActivity(Intent(Settings.ACTION_NOTIFICATION_LISTENER_SETTINGS))
        }
        button("3. Start") { start() }
        button("Stop") { startService(Intent(this, RemoteService::class.java).setAction(RemoteService.ACTION_STOP)) }
        button("Forget Mote") {
            getSharedPreferences("mote", MODE_PRIVATE).edit().remove("addr").apply()
        }
        col.addView(TextView(this).apply {
            text = "First time: turn on \"Phone remote\" in Mote Settings, then press Start. " +
                "Compare the 6 digits on both screens."
            setPadding(0, 32, 0, 0)
        })
        setContentView(col)
    }

    override fun onResume() {
        super.onResume()
        RemoteState.onChange = { runOnUiThread { render() } }
        render()
    }

    override fun onPause() { RemoteState.onChange = null; super.onPause() }

    private fun render() {
        val btOk = hasBtPermissions()
        val listenerOk = Settings.Secure.getString(contentResolver, "enabled_notification_listeners")
            ?.contains(ComponentName(this, MediaListener::class.java).flattenToString()) == true
        status.text = "Link: ${RemoteState.link}\nBluetooth permission: ${if (btOk) "yes" else "NO"}\n" +
            "Notification access: ${if (listenerOk) "yes" else "NO"}"
        now.text = RemoteState.nowPlaying
    }

    private fun neededPermissions(): Array<String> = buildList {
        if (Build.VERSION.SDK_INT >= 31) {
            add(Manifest.permission.BLUETOOTH_SCAN); add(Manifest.permission.BLUETOOTH_CONNECT)
        } else add(Manifest.permission.ACCESS_FINE_LOCATION)
        if (Build.VERSION.SDK_INT >= 33) add(Manifest.permission.POST_NOTIFICATIONS)
    }.toTypedArray()

    private fun hasBtPermissions() =
        neededPermissions().all { checkSelfPermission(it) == PackageManager.PERMISSION_GRANTED }

    private fun askPermissions() = requestPermissions(neededPermissions(), 1)

    override fun onRequestPermissionsResult(code: Int, p: Array<out String>, r: IntArray) = render()

    private fun start() {
        if (!hasBtPermissions()) { askPermissions(); return }
        if (BluetoothAdapter.getDefaultAdapter()?.isEnabled != true) {
            startActivity(Intent(BluetoothAdapter.ACTION_REQUEST_ENABLE)); return
        }
        startForegroundService(Intent(this, RemoteService::class.java))
    }
}
