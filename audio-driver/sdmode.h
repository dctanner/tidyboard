/* SPDX-License-Identifier: GPL-2.0-only */
/* RP1-only gate. Tests compile these exact transition/locking functions. */
#ifndef TIDY_SDMODE_H
#define TIDY_SDMODE_H

struct tidy_gate {
	spinlock_t lock;
	struct delayed_work work;
	struct gpio_desc *gpio; /* must NOT sleep; checked before registration */
	unsigned long delay;
	unsigned long ready;
	bool wanted;
	bool closed;
	bool retired;
};

static int tidy_open(struct tidy_gate *g)
{
	unsigned long flags;
	int ret = 0;

	spin_lock_irqsave(&g->lock, flags);
	if (g->retired)
		ret = -ENODEV;
	else
		g->closed = false;
	spin_unlock_irqrestore(&g->lock, flags);
	return ret;
}

static void tidy_write_locked(struct tidy_gate *g, int level)
{
	gpiod_set_value(g->gpio, level);
	/* RP1 set is a posted writel_relaxed. Its get uses rp1_pin_readl
	 * (store barrier, MMIO read on the same RP1). Drain the access before
	 * handing the lock to a different CPU; NOT an analog mute test.
	 */
	(void)gpiod_get_value(g->gpio);
}

static void tidy_worker(struct work_struct *work)
{
	struct tidy_gate *g = container_of(to_delayed_work(work),
					   struct tidy_gate, work);
	unsigned long flags, now;

	spin_lock_irqsave(&g->lock, flags);
	if (g->wanted && !g->closed) {
		now = jiffies;
		if (time_before(now, g->ready))
			schedule_delayed_work(&g->work, g->ready - now);
		else
			tidy_write_locked(g, 1);
	}
	spin_unlock_irqrestore(&g->lock, flags);
}

static void tidy_playback(struct tidy_gate *g, bool on)
{
	unsigned long flags;

	spin_lock_irqsave(&g->lock, flags);
	if (!g->closed) {
		if (!on) {
			g->wanted = false;
			tidy_write_locked(g, 0);
		} else if (!g->wanted) {
			g->wanted = true;
			g->ready = jiffies + g->delay;
			/* An already pending item uses the NEW deadline. */
			schedule_delayed_work(&g->work, g->delay);
		}
	}
	spin_unlock_irqrestore(&g->lock, flags);
}

static int tidy_command(struct tidy_gate *g, int stream, int cmd)
{
	if (stream != SNDRV_PCM_STREAM_PLAYBACK)
		return 0;

	switch (cmd) {
	case SNDRV_PCM_TRIGGER_START:
	case SNDRV_PCM_TRIGGER_RESUME:
	case SNDRV_PCM_TRIGGER_PAUSE_RELEASE:
		tidy_playback(g, true);
		break;
	case SNDRV_PCM_TRIGGER_STOP:
	case SNDRV_PCM_TRIGGER_SUSPEND:
	case SNDRV_PCM_TRIGGER_PAUSE_PUSH:
		tidy_playback(g, false);
		break;
	default:
		return -EINVAL;
	}
	return 0;
}

/* Only in sleepable component remove / platform shutdown. Close before
 * draining so neither a stale callback nor a late trigger can rearm. ASoC
 * serializes component remove and re-probe; shutdown additionally retires
 * the gate permanently so a later component bind cannot reopen it.
 */
static void tidy_close(struct tidy_gate *g, bool retire)
{
	unsigned long flags;

	spin_lock_irqsave(&g->lock, flags);
	if (retire)
		g->retired = true;
	g->closed = true;
	g->wanted = false;
	tidy_write_locked(g, 0);
	spin_unlock_irqrestore(&g->lock, flags);
	cancel_delayed_work_sync(&g->work);
}

#endif
