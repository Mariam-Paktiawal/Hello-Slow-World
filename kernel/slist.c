/* SPDX-License-Identifier: GPL-2.0 */

#include <linux/slist.h>
#include <linux/export.h>

void slist_add_tail(struct slist_head *new, struct slist_head *head)
{
	// TODO
}
EXPORT_SYMBOL(slist_add_tail);

void slist_del(struct slist_head *entry, struct slist_head *head)
{
	// TODO
}
EXPORT_SYMBOL(slist_del);

void slist_replace(struct slist_head *old, struct slist_head *new, struct slist_head *head)
{
	// TODO
}
EXPORT_SYMBOL(slist_replace);
