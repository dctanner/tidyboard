// SPDX-License-Identifier: GPL-2.0-only
/* Full-duplex DAI and DAPM contract adapted from googlevoicehat-codec.c,
 * Peter Malkin <petermalkin@google.com>, Copyright 2016, Raspberry Pi Linux
 * 3dd2c2c507c271d411fab2e82a2b3b7e0b6d3f16. Tidyboard-specific gate.
 */
#include <linux/gpio/consumer.h>
#include <linux/jiffies.h>
#include <linux/module.h>
#include <linux/of.h>
#include <linux/platform_device.h>
#include <linux/property.h>
#include <linux/spinlock.h>
#include <linux/workqueue.h>
#include <sound/soc.h>
#include "sdmode.h"

static int tidy_component_probe(struct snd_soc_component *c)
{
	return tidy_open(snd_soc_component_get_drvdata(c));
}

static void tidy_component_remove(struct snd_soc_component *c)
{
	tidy_close(snd_soc_component_get_drvdata(c), false);
}

static int tidy_trigger(struct snd_pcm_substream *s, int cmd,
			struct snd_soc_dai *dai)
{
	return tidy_command(snd_soc_component_get_drvdata(dai->component),
			    s->stream, cmd);
}

static const struct snd_soc_dai_ops tidy_ops = {
	.trigger = tidy_trigger,
};

#define TIDY_STREAM(label) { .stream_name = label, .channels_min = 2, \
	.channels_max = 2, .rates = SNDRV_PCM_RATE_48000, \
	.formats = SNDRV_PCM_FMTBIT_S32_LE }

static struct snd_soc_dai_driver tidy_dai = {
	.name = "voicehat-hifi", /* exact match in rpi-simple-soundcard */
	.capture = TIDY_STREAM("HiFi Capture"),
	.playback = TIDY_STREAM("HiFi Playback"),
	.ops = &tidy_ops,
	.symmetric_rate = 1,
};

static const struct snd_soc_dapm_widget tidy_widgets[] = {
	SND_SOC_DAPM_OUTPUT("Speaker"),
};
static const struct snd_soc_dapm_route tidy_routes[] = {
	{"Speaker", NULL, "HiFi Playback"},
};
static const struct snd_soc_component_driver tidy_component = {
	.probe = tidy_component_probe,
	.remove = tidy_component_remove,
	.dapm_widgets = tidy_widgets,
	.num_dapm_widgets = ARRAY_SIZE(tidy_widgets),
	.dapm_routes = tidy_routes,
	.num_dapm_routes = ARRAY_SIZE(tidy_routes),
};

static int tidy_probe(struct platform_device *pdev)
{
	struct device *dev = &pdev->dev;
	struct tidy_gate *g;
	u32 ms;
	int ret;

	if (!of_device_is_compatible(dev->of_node, "tidyboard,ordered-voicehat") ||
	    device_property_read_u32(dev, "voicehat_sdmode_delay", &ms) || ms != 5)
		return -EINVAL;
	g = devm_kzalloc(dev, sizeof(*g), GFP_KERNEL);
	if (!g)
		return -ENOMEM;
	g->gpio = devm_gpiod_get(dev, "sdmode", GPIOD_ASIS);
	if (IS_ERR(g->gpio))
		return dev_err_probe(dev, PTR_ERR(g->gpio), "SD_MODE unavailable\n");
	/* The pinned pinctrl-rp1 gpio_chip declares .can_sleep = false.
	 * Reject expanders/sleepable GPIO rather than sleeping under PCM lock.
	 */
	if (gpiod_cansleep(g->gpio) || gpiod_is_active_low(g->gpio))
		return dev_err_probe(dev, -EINVAL, "need non-sleeping active-high GPIO\n");
	ret = gpiod_direction_output(g->gpio, 0);
	if (ret)
		return dev_err_probe(dev, ret, "cannot initialize SD_MODE low\n");
	(void)gpiod_get_value(g->gpio); /* complete RP1 posted writes before bind */
	spin_lock_init(&g->lock);
	INIT_DELAYED_WORK(&g->work, tidy_worker);
	g->closed = true;
	g->delay = msecs_to_jiffies(ms);
	platform_set_drvdata(pdev, g);
	/* Last devres registered: component teardown runs before GPIO release. */
	return devm_snd_soc_register_component(dev, &tidy_component, &tidy_dai, 1);
}

static void tidy_shutdown(struct platform_device *pdev)
{
	tidy_close(platform_get_drvdata(pdev), true);
}

static const struct of_device_id tidy_ids[] = {
	{ .compatible = "tidyboard,ordered-voicehat" }, {}
};
MODULE_DEVICE_TABLE(of, tidy_ids);

static struct platform_driver tidy_driver = {
	.driver = { .name = "tidy-ordered-voicehat", .of_match_table = tidy_ids },
	.probe = tidy_probe,
	.shutdown = tidy_shutdown,
};
module_platform_driver(tidy_driver);

MODULE_DESCRIPTION("Tidyboard serialized RP1 VoiceHAT-compatible codec");
MODULE_VERSION("1.0");
MODULE_LICENSE("GPL v2");
