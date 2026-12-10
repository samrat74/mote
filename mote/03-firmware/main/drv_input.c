#include "drv_input.h"
#include "board.h"
#include "drv_i2c_dev.h"
#include "driver/gpio.h"
#include "esp_sleep.h"
#include "esp_timer.h"
#include "freertos/FreeRTOS.h"
#include "freertos/queue.h"
#include "freertos/semphr.h"
#include "freertos/task.h"

static QueueHandle_t s_q;
static SemaphoreHandle_t s_irq, s_any;
static volatile int64_t s_irq_us;
static const int k_keys[] = {PIN_KEY_CENTRE, PIN_KEY_SIDE1, PIN_KEY_SIDE2, PIN_KEY_SIDE3};
static const mote_key_t k_codes[] = {MOTE_KEY_CENTRE, MOTE_KEY_SIDE1, MOTE_KEY_SIDE2, MOTE_KEY_SIDE3};

static void IRAM_ATTR isr(void *arg) {
    (void)arg;
    BaseType_t w = pdFALSE;
    s_irq_us = esp_timer_get_time();
    xSemaphoreGiveFromISR(s_irq, &w);
    portYIELD_FROM_ISR(w);
}

static void push(mote_key_t k) { xQueueSend(s_q, &k, 0); xSemaphoreGive(s_any); }

static void task(void *arg) {
    (void)arg;
    bool was[4] = {0};
    for (;;) {
        xSemaphoreTake(s_irq, pdMS_TO_TICKS(50));  /* also polls while a key is held */
        for (int i = 0; i < 4; i++) {
            if (k_keys[i] < 0) continue;
            bool down = gpio_get_level(k_keys[i]) == 0;
            if (down && !was[i]) push(k_codes[i]);  /* press edge; debounce by 50 ms poll */
            was[i] = down;
        }
        if (PIN_TOUCH_INT >= 0 && gpio_get_level(PIN_TOUCH_INT) == 0) {
            bool touching;
            int st = wheel_read_steps(&touching);
            for (; st > 0; st--) push(MOTE_WHEEL_CW);
            for (; st < 0; st++) push(MOTE_WHEEL_CCW);
        }
    }
}

void input_init(void) {
    s_q = xQueueCreate(32, sizeof(mote_key_t));
    s_irq = xSemaphoreCreateBinary();
    s_any = xSemaphoreCreateBinary();
    gpio_install_isr_service(0);
    for (int i = 0; i < 5; i++) {
        int pin = i < 4 ? k_keys[i] : PIN_TOUCH_INT;
        if (pin < 0) continue;
        gpio_config_t c = {.pin_bit_mask = 1ULL << pin, .mode = GPIO_MODE_INPUT,
                           .pull_up_en = GPIO_PULLUP_ENABLE, .intr_type = GPIO_INTR_ANYEDGE};
        gpio_config(&c);
        gpio_isr_handler_add(pin, isr, NULL);
    }
    xTaskCreate(task, "input", 3072, NULL, 6, NULL);
}

mote_key_t input_get(void) {
    mote_key_t k;
    return xQueueReceive(s_q, &k, 0) == pdTRUE ? k : MOTE_KEY_NONE;
}
bool input_wait(uint32_t ms) {
    if (uxQueueMessagesWaiting(s_q)) return true;
    return xSemaphoreTake(s_any, pdMS_TO_TICKS(ms)) == pdTRUE;
}
int64_t input_last_irq_us(void) { return s_irq_us; }
void input_inject(mote_key_t k) { s_irq_us = esp_timer_get_time(); push(k); }

void input_sleep_wake_enable(void) {
    for (int i = 0; i < 5; i++) {
        int pin = i < 4 ? k_keys[i] : PIN_TOUCH_INT;
        if (pin >= 0) gpio_wakeup_enable(pin, GPIO_INTR_LOW_LEVEL);
    }
    esp_sleep_enable_gpio_wakeup();
}
