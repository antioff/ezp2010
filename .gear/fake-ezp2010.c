/*
 * fake-ezp2010.c: имитация программатора EZP2010 для проверки ezp без
 * железа (LD_PRELOAD вместо системной libusb). Используется в %check.
 *
 * Состояние «устройства» хранится между запусками ezp в файле FAKE_STATE,
 * как и у настоящего программатора, который остаётся включённым.
 * Имитируется ПРЕДПОЛАГАЕМОЕ поведение прошивки: SET_CONFIGURATION
 * сбрасывает data toggle только у хоста, а прошивка свой не сбрасывает и
 * отбрасывает пакет с неожиданным toggle как повтор. Сброс USB выравнивает
 * обе стороны. На настоящей прошивке это предположение проверяется отдельно.
 *
 * Переменные: FAKE_STATE файл состояния (обязательно); FAKE_DEAD=1 не
 * отвечать; FAKE_SHORT=1 оборвать данные чтения; FAKE_ZLP=1 завершать
 * данные чтения пустым пакетом; FAKE_FLAKY=1 менять один байт при каждом
 * чтении; FAKE_BADTEST=1 самотест с ошибкой.
 */
#include <libusb.h>
#include <fcntl.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <sys/mman.h>
#include <unistd.h>

#define CHIP (1 << 20)
#define MAXP (CHIP / 64 + 64)

static struct state {
	int host_out, host_in, dev_out, dev_in;	/* toggles */
	int setconfigs, resets;			/* счётчики для проверок */
	int head, tail;				/* очередь пакетов IN */
	int wleft, wpos;			/* идёт запись микросхемы */
	int len[MAXP];
	unsigned char pkt[MAXP][64];
	unsigned char mem[CHIP];
} *s;

static struct libusb_endpoint_descriptor ep[2] = {
	{ .bEndpointAddress = 0x81, .bmAttributes = 2, .wMaxPacketSize = 64 },
	{ .bEndpointAddress = 0x02, .bmAttributes = 2, .wMaxPacketSize = 64 },
};
static struct libusb_interface_descriptor alt = { .bNumEndpoints = 2, .endpoint = ep };
static struct libusb_interface ifc = { .altsetting = &alt, .num_altsetting = 1 };
static struct libusb_config_descriptor cfg = {
	.bNumInterfaces = 1, .bConfigurationValue = 1, .interface = &ifc };

static int flag(const char *n) { const char *v = getenv(n); return v && *v == '1'; }

static void push(const void *d, int n)
{
	if (s->tail < MAXP) {
		memcpy(s->pkt[s->tail], d, n);
		s->len[s->tail++] = n;
	}
}

static void command(const unsigned char *d, int n)
{
	unsigned char r[32] = { 0 };

	if (flag("FAKE_DEAD")) return;
	if (s->wleft > 0) {
		if (n > s->wleft) n = s->wleft;
		memcpy(s->mem + s->wpos, d, n);
		s->wpos += n; s->wleft -= n;
		return;
	}
	switch (d[0]) {
	case 0x17:
		r[0] = 0x17; r[1] = 0x1e; strcpy((char *)r + 2, "FAKE-VERSION-12");
		push(r, 32); break;
	case 0x18:
		memcpy(r, "\x18\x10" "SERIAL-1234567", 16);
		push(r, 18); break;
	case 0xf3:
		push("\xf3\x01\x00", 3); 
		if (flag("FAKE_BADTEST")) push("Hardware test error!", 20);
		else push("Hardware test ok!", 17);
		break;
	case 0x11: {
		int size = d[7] << 24 | d[8] << 16 | d[9] << 8 | d[10];
		push("\x11\x01\x00", 3);
		if (flag("FAKE_FLAKY")) s->mem[size / 2] ^= 1;	/* плохой контакт */
		if (flag("FAKE_SHORT")) size = size / 2 + 1;
		for (int i = 0; i < size; i += 64)
			push(s->mem + i, size - i < 64 ? size - i : 64);
		if (flag("FAKE_ZLP") && size % 4096 == 0) push("", 0);
		break; }
	case 0x15:	/* код EF 13, первая с ним в списке W25P80 */
		push("\x15\x02\xef\x13", 4); break;
	case 0x14:
		push("\x14\x01\x01", 3); break;
	case 0x13:
		memset(s->mem, 0xff, CHIP);
		push("\x13\x01\x00", 3); break;
	case 0x12:
		s->wleft = d[7] << 24 | d[8] << 16 | d[9] << 8 | d[10];
		s->wpos = 0;
		push("\x12\x01\x01", 3); break;
	}
}

int libusb_init(libusb_context **c)
{
	int fd = open(getenv("FAKE_STATE"), O_RDWR | O_CREAT, 0600);
	if (fd < 0 || ftruncate(fd, sizeof *s)) return LIBUSB_ERROR_IO;
	s = mmap(0, sizeof *s, PROT_READ | PROT_WRITE, MAP_SHARED, fd, 0);
	close(fd);
	if (s == MAP_FAILED) return LIBUSB_ERROR_NO_MEM;
	if (c) *c = (void *)s;
	return 0;
}
libusb_device_handle *libusb_open_device_with_vid_pid(libusb_context *c, uint16_t v, uint16_t p)
{ return (void *)s; }
libusb_device *libusb_get_device(libusb_device_handle *h) { return (void *)s; }
libusb_device *libusb_ref_device(libusb_device *d) { return d; }
void libusb_unref_device(libusb_device *d) { }
void libusb_close(libusb_device_handle *h) { }
int libusb_get_config_descriptor(libusb_device *d, uint8_t i, struct libusb_config_descriptor **o)
{ *o = &cfg; return 0; }
void libusb_free_config_descriptor(struct libusb_config_descriptor *c) { }
int libusb_set_auto_detach_kernel_driver(libusb_device_handle *h, int e) { return 0; }
int libusb_claim_interface(libusb_device_handle *h, int i) { return 0; }
int libusb_release_interface(libusb_device_handle *h, int i) { return 0; }
int libusb_get_configuration(libusb_device_handle *h, int *c) { *c = 1; return 0; }
int libusb_set_configuration(libusb_device_handle *h, int c)
{ s->host_out = s->host_in = 0; s->setconfigs++; return 0; }
int libusb_reset_device(libusb_device_handle *h)
{
	s->host_out = s->host_in = s->dev_out = s->dev_in = 0;
	s->head = s->tail = s->wleft = 0; s->resets++;
	return 0;
}

int libusb_bulk_transfer(libusb_device_handle *h, unsigned char e,
	unsigned char *d, int len, int *done, unsigned timeout)
{
	*done = 0;
	if (e == 0x02) {
		int off = 0;
		do {
			int n = len - off < 64 ? len - off : 64;
			if (s->host_out == s->dev_out) {
				if (n) command(d + off, n);
				s->dev_out ^= 1;
			}		/* иначе повтор: подтверждён и отброшен */
			s->host_out ^= 1;
			off += n;
		} while (off < len);
		*done = len;
		return 0;
	}
	while (s->head < s->tail) {
		int n = s->len[s->head], lost = s->host_in != s->dev_in;
		if (!lost && *done + n > len) return LIBUSB_ERROR_OVERFLOW;
		if (!lost) memcpy(d + *done, s->pkt[s->head], n);
		s->dev_in ^= 1;
		if (++s->head == s->tail) s->head = s->tail = 0;
		if (lost) continue;
		s->host_in ^= 1;
		*done += n;
		if (n < 64 || *done == len) return 0;
	}
	return LIBUSB_ERROR_TIMEOUT;	/* без настоящего ожидания */
}
