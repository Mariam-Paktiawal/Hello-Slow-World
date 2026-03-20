/* SPDX-License-Identifier: GPL-2.0 */

#ifndef _LINUX_SLIST_H
#define _LINUX_SLIST_H

#include <linux/stddef.h>

struct slist_head {
	struct slist_head *next;
};

#define SLIST_HEAD_INIT(name) { .next = &(name) }

static inline void INIT_SLIST_HEAD(struct slist_head *head)
{
	head->next = head;
}

static inline int slist_empty(const struct slist_head *head)
{
	return head->next == head;
}

void slist_add_tail(struct slist_head *new, struct slist_head *head);
void slist_del(struct slist_head *entry, struct slist_head *head);
void slist_replace(struct slist_head *old, struct slist_head *new, struct slist_head *head);

#define slist_for_each(pos, head) \
	for (pos = (head)->next; pos != (head); pos = pos->next)

#endif /* _LINUX_SLIST_H */
