/* SPDX-License-Identifier: GPL-2.0 */

#include <linux/slist.h>
#include <linux/export.h>

void slist_add_tail(struct slist_head *new, struct slist_head *head)
{
       struct slist_head *cur = head;

       while (cur->next != head)
           cur = cur->next;

       new->next = head;
       cur->next = new;    
}
EXPORT_SYMBOL(slist_add_tail);

void slist_del(struct slist_head *entry, struct slist_head *head)
{
	struct slist_head *cur = head;

        while (cur->next != head && cur->next != entry)
            cur = cur->next;

        if (cur->next == entry)
            cur->next = entry->next;  
}
EXPORT_SYMBOL(slist_del);

void slist_replace(struct slist_head *old, struct slist_head *new, struct slist_head *head)
{
	struct slist_head *cur = head;

        while (cur->next != head && cur->next != old)
            cur = cur->next;

        if (cur->next == old) {
            new->next = old->next;
            cur->next = new;
}
}
EXPORT_SYMBOL(slist_replace);
