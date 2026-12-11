// Card music player. Planned software. Not yet built on hardware.
// Decoder: micro-opus (Apache-2.0 wrapper + BSD libopus), chosen because its licence fits the
// MIT firmware and it is tuned for the ESP32-S3 (about 8 % CPU for 48 kHz stereo CELT).
#include "mote_player.h"
#include "codec_tlv320dac3100.h"
#include "mote_dsp.h"
#include "mote_playlist.h"
#include "micro_opus/ogg_opus_decoder.h"
#include "driver/i2s_std.h"
#include "esp_heap_caps.h"
#include "esp_log.h"
#include "esp_timer.h"
#include "freertos/FreeRTOS.h"
#include "freertos/queue.h"
#include "freertos/semphr.h"
#include "freertos/task.h"
#include <cstdio>
#include <cstdlib>
#include <cstring>

static const char *TAG = "player";

namespace {
enum Cmd : uint8_t { PLAYLIST, TOGGLE, NEXT, PREV, VOLUME, DSP, BROWN, STOP };
struct Msg { Cmd cmd; int arg; char path[MOTE_PATH_MAX]; };

constexpr int kMaxTracks = 1000;
constexpr size_t kInBuf = 4096;
constexpr size_t kOutFrames = 5760;      // 120 ms at 48 kHz: largest Opus packet
constexpr uint32_t kRate = 48000;        // Opus always decodes at 48 kHz (R4.2)

mote_player_cfg_t cfg;
QueueHandle_t q;
SemaphoreHandle_t lock;
i2s_chan_handle_t tx;
bool i2s_on;
char (*tracks)[MOTE_PATH_MAX];           // in PSRAM
char (*titles)[64];
int ntracks, cur = -1;
bool playing, brown;
mote_dsp_t dsp;
mote_brown_t bn;
mote_player_status_t st;
int volume = 12;
uint32_t idle_ms;

int64_t last_jack_us;
int jack_state = -1;     // -1 unknown, 0 speaker, 1 headphones
// Jack detect is read in the player task, because this task owns the codec page register.
void jack_poll(bool force) {
    int64_t now = esp_timer_get_time();
    if (!force && now - last_jack_us < 500000) return;
    last_jack_us = now;
    bool ok = false;
    bool hp = codec_jack_plugged(&ok);
    if (!ok) return;
    if (hp != (jack_state == 1)) {
        jack_state = hp;
        codec_route(!hp);
        xSemaphoreTake(lock, portMAX_DELAY); st.headphones = hp; xSemaphoreGive(lock);
        ESP_LOGI(TAG, "output: %s", hp ? "headphones" : "speaker");
    }
}

void i2s_start() {
    if (i2s_on || cfg.bclk < 0) return;
    codec_power(true);
    jack_poll(true);
    i2s_channel_enable(tx);   // takes a PM lock: no light sleep while audio plays
    i2s_on = true;
}
void i2s_stop() {
    if (!i2s_on) return;
    i2s_channel_disable(tx);
    i2s_on = false;
}

int add_track(const mote_pl_entry_t *e, void *) {
    if (ntracks >= kMaxTracks) return 1;
    strncpy(tracks[ntracks], e->path, MOTE_PATH_MAX - 1);
    tracks[ntracks][MOTE_PATH_MAX - 1] = 0;
    const char *t = e->title;
    int tl = e->title_len;
    if (!t) {                                    // no #EXTINF: use the file name
        t = strrchr(e->path, '/'); t = t ? t + 1 : e->path;
        tl = (int)strlen(t) - 5;                 // drop ".opus"
    }
    if (tl > 63) tl = 63;
    if (tl < 0) tl = 0;
    memcpy(titles[ntracks], t, (size_t)tl); titles[ntracks][tl] = 0;
    ntracks++;
    return 0;
}

void skip_cb(int line, mote_pl_skip_t why, void *) { ESP_LOGW(TAG, "playlist line %d skipped (%d)", line, why); }

bool card() { return !cfg.card_ensure || cfg.card_ensure(); }

void load_playlist(const char *card_path) {
    char full[MOTE_PATH_MAX + 16];
    if (!card()) { ESP_LOGW(TAG, "no card"); return; }
    snprintf(full, sizeof full, "%s%s", cfg.mount, card_path);
    FILE *f = fopen(full, "rb");
    if (!f) { ESP_LOGW(TAG, "no %s", full); return; }
    size_t cap = 64 * 1024;
    char *buf = (char *)heap_caps_malloc(cap, MALLOC_CAP_SPIRAM);
    size_t n = buf ? fread(buf, 1, cap, f) : 0;
    fclose(f);
    ntracks = 0;
    mote_playlist_parse(card_path, buf, n, add_track, skip_cb, nullptr);
    heap_caps_free(buf);
    cur = ntracks ? 0 : -1;
    ESP_LOGI(TAG, "%s: %d tracks", card_path, ntracks);
}

// Duration: last Ogg page granule position (48 kHz samples) minus pre-skip.
uint32_t duration_s(FILE *f, uint16_t pre_skip) {
    long here = ftell(f);
    static uint8_t tail[8192];
    fseek(f, 0, SEEK_END);
    long size = ftell(f);
    long from = size > (long)sizeof tail ? size - (long)sizeof tail : 0;
    fseek(f, from, SEEK_SET);
    size_t n = fread(tail, 1, sizeof tail, f);
    fseek(f, here, SEEK_SET);
    for (long i = (long)n - 27; i >= 0; i--) {
        if (memcmp(tail + i, "OggS", 4) == 0) {
            uint64_t g = 0;
            for (int k = 7; k >= 0; k--) g = g << 8 | tail[i + 6 + k];
            return g > pre_skip ? (uint32_t)((g - pre_skip) / kRate) : 0;
        }
    }
    return 0;
}

bool handle(const Msg &m) {   // returns true if the current track must stop
    switch (m.cmd) {
    case PLAYLIST: load_playlist(m.path); playing = cur >= 0; return true;
    case TOGGLE: playing = !playing && cur >= 0; return false;
    case NEXT: if (ntracks) cur = (cur + 1) % ntracks; return true;
    case PREV: if (ntracks) cur = (cur + ntracks - 1) % ntracks; return true;
    case VOLUME: volume = m.arg; codec_volume(volume); return false;
    case DSP: dsp.crossfeed = m.arg & 1; dsp.hrtf = m.arg & 2; return false;
    case BROWN: brown = m.arg; return false;
    case STOP: playing = false; brown = false; return true;
    }
    return false;
}

void play_track(int16_t *out, uint8_t *in) {
    char full[MOTE_PATH_MAX + 16];
    snprintf(full, sizeof full, "%s%s", cfg.mount, tracks[cur]);
    if (!card()) { playing = false; return; }
    FILE *f = fopen(full, "rb");
    if (!f) { ESP_LOGW(TAG, "missing %s", full); cur = (cur + 1) % ntracks; return; }
    micro_opus::OggOpusDecoder dec(false, kRate, 2);   // CRC off for local files; always stereo out
    size_t have = 0, off = 0;
    uint64_t frames_out = 0;
    bool dur_done = false;
    xSemaphoreTake(lock, portMAX_DELAY);
    strncpy(st.title, titles[cur], sizeof st.title - 1);
    st.track = cur; st.ntracks = ntracks; st.dur_s = 0; st.pos_s = 0;
    xSemaphoreGive(lock);
    i2s_start();
    for (;;) {
        Msg m;
        while (xQueueReceive(q, &m, playing ? 0 : pdMS_TO_TICKS(200)) == pdTRUE) {
            if (handle(m)) { fclose(f); return; }
        }
        if (!playing) { i2s_stop(); continue; }
        i2s_start();
        if (off == have) { have = fread(in, 1, kInBuf, f); off = 0; }
        if (have == 0) { fclose(f); cur = cur + 1 < ntracks ? cur + 1 : -1; if (cur < 0) playing = false; return; }
        size_t used = 0, frames = 0;
        auto r = dec.decode(in + off, have - off, (uint8_t *)out, kOutFrames * 4, used, frames);
        off += used;
        if (r != micro_opus::OGG_OPUS_OK) { ESP_LOGW(TAG, "decode error %d", (int)r); fclose(f); cur = (cur + 1) % ntracks; return; }
        if (!dur_done && dec.get_sample_rate()) { uint32_t d = duration_s(f, dec.get_pre_skip()); xSemaphoreTake(lock, portMAX_DELAY); st.dur_s = d; xSemaphoreGive(lock); dur_done = true; }
        if (frames == 0) continue;
        jack_poll(false);
        mote_dsp_run(&dsp, out, frames);
        size_t w;
        i2s_channel_write(tx, out, frames * 4, &w, portMAX_DELAY);
        frames_out += frames;
        xSemaphoreTake(lock, portMAX_DELAY);
        st.pos_s = (uint32_t)(frames_out / kRate);
        xSemaphoreGive(lock);
    }
}

void task(void *) {
    auto *out = (int16_t *)heap_caps_malloc(kOutFrames * 4, MALLOC_CAP_INTERNAL | MALLOC_CAP_8BIT);
    auto *in = (uint8_t *)heap_caps_malloc(kInBuf, MALLOC_CAP_INTERNAL | MALLOC_CAP_8BIT);
    for (;;) {
        xSemaphoreTake(lock, portMAX_DELAY);
        st.playing = playing; st.active = cur >= 0;
        xSemaphoreGive(lock);
        if (playing && cur >= 0) { play_track(out, in); continue; }
        if (brown) {                               // focus timer noise, 10 ms blocks
            i2s_start();
            mote_brown_fill(&bn, out, 480, 256);
            size_t w;
            i2s_channel_write(tx, out, 480 * 4, &w, portMAX_DELAY);
            Msg m;
            while (xQueueReceive(q, &m, 0) == pdTRUE) handle(m);
            continue;
        }
        i2s_stop();
        Msg m;
        if (xQueueReceive(q, &m, pdMS_TO_TICKS(1000)) == pdTRUE) { handle(m); idle_ms = 0; }
        else if ((idle_ms += 1000) >= 10000) codec_power(false);   // codec off after 10 s idle
    }
}

void send(Cmd c, int arg, const char *path = nullptr) {
    if (!q) return;
    Msg m{};
    m.cmd = c; m.arg = arg;
    if (path) strncpy(m.path, path, MOTE_PATH_MAX - 1);
    xQueueSend(q, &m, pdMS_TO_TICKS(100));
}
}  // namespace

extern "C" {
bool mote_player_init(const mote_player_cfg_t *c) {
    cfg = *c;
    tracks = (char (*)[MOTE_PATH_MAX])heap_caps_calloc(kMaxTracks, MOTE_PATH_MAX, MALLOC_CAP_SPIRAM);
    titles = (char (*)[64])heap_caps_calloc(kMaxTracks, 64, MALLOC_CAP_SPIRAM);
    if (!tracks || !titles) return false;
    mote_xfeed_init(&dsp.xf, kRate, 700.0f, -8.0f);
    size_t hr_len = 64 * 1024;                         // HRTF buffers in PSRAM (R4.5)
    mote_hrtf_init(&dsp.hr, kRate, heap_caps_malloc(hr_len, MALLOC_CAP_SPIRAM), hr_len);
    mote_brown_init(&bn, 12345);
    if (c->bclk >= 0) {
        i2s_chan_config_t cc = I2S_CHANNEL_DEFAULT_CONFIG(I2S_NUM_0, I2S_ROLE_MASTER);
        cc.auto_clear = true;
        ESP_ERROR_CHECK(i2s_new_channel(&cc, &tx, nullptr));
        i2s_std_config_t sc = {
            .clk_cfg = I2S_STD_CLK_DEFAULT_CONFIG(kRate),
            .slot_cfg = I2S_STD_PHILIPS_SLOT_DEFAULT_CONFIG(I2S_DATA_BIT_WIDTH_16BIT, I2S_SLOT_MODE_STEREO),
            .gpio_cfg = {.mclk = I2S_GPIO_UNUSED, .bclk = (gpio_num_t)c->bclk, .ws = (gpio_num_t)c->ws,
                         .dout = (gpio_num_t)c->dout, .din = I2S_GPIO_UNUSED, .invert_flags = {}},
        };
        sc.slot_cfg.slot_bit_width = I2S_SLOT_BIT_WIDTH_32BIT;   // BCLK = 64 fs for the codec PLL
        ESP_ERROR_CHECK(i2s_channel_init_std_mode(tx, &sc));
        codec_cfg_t k = {c->i2c, c->pwr_en, c->reset};
        if (codec_init(&k) != ESP_OK) ESP_LOGE(TAG, "codec not found");
        codec_volume(volume);
    }
    lock = xSemaphoreCreateMutex();
    q = xQueueCreate(8, sizeof(Msg));
    // Core 1, so the UI on core 0 never blocks audio.
    return xTaskCreatePinnedToCore(task, "player", 8192, nullptr, 10, nullptr, 1) == pdPASS;
}
void mote_player_play_playlist(const char *p) { send(PLAYLIST, 0, p); }
void mote_player_toggle(void) { send(TOGGLE, 0); }
void mote_player_stop(void) { send(STOP, 0); }
void mote_player_next(void) { send(NEXT, 0); }
void mote_player_prev(void) { send(PREV, 0); }
void mote_player_volume(int v) { send(VOLUME, v); }
void mote_player_dsp(bool xf, bool hrtf) { send(DSP, (xf ? 1 : 0) | (hrtf ? 2 : 0)); }
void mote_player_brown_noise(bool on) { send(BROWN, on); }
void mote_player_status(mote_player_status_t *o) {
    if (!lock) { memset(o, 0, sizeof *o); return; }
    xSemaphoreTake(lock, portMAX_DELAY); *o = st; xSemaphoreGive(lock);
}
}
