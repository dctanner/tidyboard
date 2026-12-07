// SPDX-License-Identifier: GPL-2.0-only
/* Offline shim for the exact gate in the module, not kernel execution. */
#include <assert.h>
#include <errno.h>
#include <limits.h>
#include <pthread.h>
#include <semaphore.h>
#include <stdbool.h>
#include <stddef.h>
#include <stdio.h>
/* trigger commands are kernel-internal. Only distinctness matters here. */
enum { SNDRV_PCM_TRIGGER_START, SNDRV_PCM_TRIGGER_RESUME,
       SNDRV_PCM_TRIGGER_PAUSE_RELEASE, SNDRV_PCM_TRIGGER_STOP,
       SNDRV_PCM_TRIGGER_SUSPEND, SNDRV_PCM_TRIGGER_PAUSE_PUSH };
#define SNDRV_PCM_STREAM_PLAYBACK 0
#define SNDRV_PCM_STREAM_CAPTURE 1

typedef pthread_mutex_t spinlock_t;
static _Thread_local bool held, contender;
static sem_t inside_high, release_high, contested;
static bool block_high;
static void take(spinlock_t *l)
{
	assert(!held);
	if (contender) {
		/* Worker is at its final write, rather than merely scheduled. */
		assert(pthread_mutex_trylock(l) == EBUSY);
		assert(sem_post(&contested) == 0);
	}
	assert(pthread_mutex_lock(l) == 0);
	held = true;
}
#define spin_lock_irqsave(l,f) do { (f) = 0; take(l); } while (0)
#define spin_unlock_irqrestore(l,f) do { (void)(f); assert(held); held = false; assert(!pthread_mutex_unlock(l)); } while (0)
#define container_of(p,t,m) ((t *)((char *)(p) - offsetof(t,m)))
#define to_delayed_work(p) container_of(p,struct delayed_work,work)
#define time_before(a,b) ((long)((a)-(b)) < 0)
static unsigned long jiffies;
struct gpio_desc { int value, writes, posted; };
struct work_struct { char dummy; };
struct delayed_work { struct work_struct work; bool pending; unsigned long due; };
static void schedule_delayed_work(struct delayed_work *w, unsigned long d)
{
	assert(held);
	if (!w->pending) { w->due = jiffies + d; w->pending = true; }
}
static void cancel_delayed_work_sync(struct delayed_work *w)
{
	assert(!held); w->pending = false;
}
static void gpiod_set_value(struct gpio_desc *gpio, int value)
{
	assert(held);
	if (value && block_high) {
		assert(!sem_post(&inside_high));
		assert(!sem_wait(&release_high));
	}
	gpio->posted = value; gpio->writes++;
}
static int gpiod_get_value(struct gpio_desc *gpio)
{
	assert(held);
	gpio->value = gpio->posted;
	return gpio->value;
}
#include "sdmode.h"

static struct gpio_desc pin;
static struct tidy_gate g = { .lock = PTHREAD_MUTEX_INITIALIZER, .delay = 5, .gpio = &pin };
#define play(cmd) assert(!tidy_command(&g, SNDRV_PCM_STREAM_PLAYBACK, SNDRV_PCM_TRIGGER_##cmd))
#define cap(cmd) assert(!tidy_command(&g, SNDRV_PCM_STREAM_CAPTURE, SNDRV_PCM_TRIGGER_##cmd))
static void *dispatch(void *unused)
{
	(void)unused;
	assert(g.work.pending && !time_before(jiffies, g.work.due));
	g.work.pending = false; /* workqueue takes the pending bit before callback */
	tidy_worker(&g.work.work);
	return NULL;
}
static void *stop_or_close(void *close)
{
	contender = true;
	if (close) tidy_close(&g, false); else play(STOP);
	return NULL;
}
static void contested_stop(bool close)
{
	pthread_t a, b;
	block_high = true; play(START); jiffies += 5;
	assert(!pthread_create(&a, NULL, dispatch, NULL));
	assert(!sem_wait(&inside_high));
	assert(!pthread_create(&b, NULL, stop_or_close, close ? &g : NULL));
	assert(!sem_wait(&contested)); /* STOP actually tried to take held lock */
	assert(!sem_post(&release_high));
	assert(!pthread_join(a, NULL)); assert(!pthread_join(b, NULL));
	assert(!pin.value && !g.wanted && g.closed == close && !g.work.pending);
	block_high = false;
}
/* Negative control matching the old worker past the point where
 * cancel_delayed_work() can remove it. No real GPIO or kernel callback. */
static int old_pin;
static void *vendor_worker(void *unused)
{
	(void)unused;
	assert(!sem_post(&inside_high));
	assert(!sem_wait(&release_high));
	old_pin = 1; /* unconditional set, even though STOP returned */
	return NULL;
}
int main(void)
{
	pthread_t old;
	assert(!sem_init(&inside_high, 0, 0) && !sem_init(&release_high, 0, 0) &&
	       !sem_init(&contested, 0, 0));
	assert(!pthread_create(&old, NULL, vendor_worker, NULL));
	assert(!sem_wait(&inside_high)); old_pin = 0; /* vendor STOP */
	assert(!sem_post(&release_high)); assert(!pthread_join(old, NULL));
	assert(old_pin == 1); puts("NEGATIVE CONTROL: vendor order ends high after STOP");
	cap(START); assert(!g.wanted && !g.work.pending && !pin.writes);
	/* Old worker already dispatched but STOP gets the gate first. */
	play(START); jiffies += 5; g.work.pending = false;
	play(STOP); tidy_worker(&g.work.work); assert(pin.writes == 1 && !pin.value);
	/* Worker gets the gate first: vendor wrote high AFTER STOP low here. */
	contested_stop(false);
	/* Old pending timer fires at its original deadline AFTER rapid restart.
	 * New deadline wraps; early callback must not enable until that time.
	 */
	jiffies = ULONG_MAX - 5; play(RESUME); jiffies += 3; play(SUSPEND);
	play(PAUSE_RELEASE); cap(STOP); jiffies += 2; dispatch(NULL);
	assert(!pin.value && g.work.pending && g.work.due == 2);
	jiffies += 3; dispatch(NULL); assert(pin.value && !g.work.pending);
	cap(PAUSE_PUSH); assert(pin.value); play(PAUSE_PUSH); assert(!pin.value);
	contested_stop(true);
	play(START); cap(START); tidy_worker(&g.work.work);
	assert(!pin.value && !g.work.pending && !g.wanted);
	assert(!tidy_open(&g)); play(START); assert(g.work.pending);
	tidy_close(&g, true); play(RESUME); tidy_worker(&g.work.work);
	assert(tidy_open(&g) == -ENODEV && !pin.value && !g.work.pending);
	puts("PASS: worker before/after STOP; stale timer and wrapped restart deadline; capture isolation; remove/rebind; permanent shutdown");
}
