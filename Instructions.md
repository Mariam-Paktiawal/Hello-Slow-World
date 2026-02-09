COM 274, Linux Kernel Internals: Data Structures for Open Computing
===================================================================
# Project #1: Hello, Slow World

## General Information

In this project, you will replace the Linux kernel's doubly-linked process list with a singly-linked one, hidden behind a kernel configuration option. When enabled, the `tasks` field in `task_struct` changes from `struct list_head` (two pointers) to `struct slist_head` (one pointer). This turns _O(1)_ process creation and exit into _O(n)_ operations, because a singly-linked list must traverse to find the tail for insertion and to find the predecessor for removal. You will then benchmark both kernels and produce evidence of the performance difference.

## Steps

### Part 1: Setup

1. Connect to the course server using SSH.

        ssh auca

2. Clone your project repository from GitHub if you have not done so already.

        git clone <your-repository-url>
        cd project-1-*

    When Git asks for your username, enter your GitHub username or the email address associated with your GitHub account. When it asks for your password, do not enter your GitHub password. Instead, use a personal access token (classic) generated from your GitHub account settings. See [this guide](https://docs.github.com/en/authentication/keeping-your-account-and-data-secure/managing-your-personal-access-tokens) for instructions on how to create one.

3. Set your name and e-mail address in Git if you have not done so.

        git config --global user.name "First Last Name"
        git config --global user.email "email@example.com"

    You can set any name and email you like, but we strongly recommend using your university email address and your first and last name so that your commits are easy to identify.

4. Create a fresh copy of the kernel source tree. If you have a `~/linux-6.8.0-94` directory from a previous lab or attempt, remove it first. The clean kernel sources are located at `/usr/local/src/linux-6.8.0-94`.

        rm -rf ~/linux-6.8.0-94
        cp -r /usr/local/src/linux-6.8.0-94 ~/linux-6.8.0-94
        cd ~/linux-6.8.0-94

5. Initialize a Git repository inside your kernel copy so you can track your changes and generate patches later.

        git init
        git add -A
        git commit -m "Initial commit"

### Part 2: Study the Existing Code

Before writing any code, examine how the kernel currently manages the process list.

6. Open `include/linux/types.h` and find the definition of `struct list_head`. Notice that it has two pointers: `next` and `prev`. This is the doubly-linked list node used throughout the kernel. The list is circular: the last node's `next` points back to the head, and the head's `prev` points to the last node.

        vim include/linux/types.h

7. Open `include/linux/sched.h` and find `struct task_struct`. Locate the `tasks` field, which is a `struct list_head` that links every process into the global process list.

        vim include/linux/sched.h

    Use the Elixir cross-reference at <https://elixir.bootlin.com/linux/v6.8/source/include/linux/sched.h> to navigate more easily.

8. Open `kernel/fork.c` and find the `copy_process()` function. Locate the line:

        list_add_tail_rcu(&p->tasks, &init_task.tasks);

    This adds the newly forked process to the global task list. The operation is _O(1)_ because the doubly-linked list has a `prev` pointer on the head that directly reaches the tail.

9. Open `kernel/exit.c` and find the `__unhash_process()` function (called from `release_task()`). Locate the line:

        list_del_rcu(&p->tasks);

    This removes the exiting process from the global task list. Because `struct list_head` has both `next` and `prev` pointers, `list_del_rcu()` can unlink the node in _O(1)_, without traversing the list.

10. Open `include/linux/sched/signal.h` and find the `next_task()` and `for_each_process()` macros:

        vim include/linux/sched/signal.h

    Notice that `next_task(p)` accesses `p->tasks.next` and wraps it in `list_entry_rcu` to get the containing `task_struct`. The `for_each_process` macro iterates from `init_task` until it wraps back to `init_task`, relying on the circular list property.

    Search for any use of `tasks.prev` in the kernel:

        grep -rn '\.tasks\.prev\|->tasks\.prev' include/ kernel/

    You should get zero results. The `prev` pointer on the `tasks` field is maintained by `list_add_tail_rcu` and `list_del_rcu` but is never read. This is the opening for the sabotage: we can replace the doubly-linked list with a singly-linked one without breaking any code that reads the list, because nothing reads `prev`.

11. Open `fs/exec.c` and find the `de_thread()` function. Locate the line:

        list_replace_rcu(&leader->tasks, &tsk->tasks);

    This swaps one task for another in the process list during `exec()`. We will need a singly-linked equivalent (`slist_replace`).

12. Open `kernel/cgroup/cgroup.c` and find the `cgroup_init_subsys()` function. Locate:

        BUG_ON(!list_empty(&init_task.tasks));

    This is an assertion that the task list is empty during early boot. We will need to replace `list_empty` with `slist_empty` when the config option is enabled.

13. Understand that if we replace `struct list_head` with a singly-linked `struct slist_head` (only a `next` pointer), the list remains circular (last node's `next` points back to the head), but now insertion at the tail requires _O(n)_ traversal to find the end, and removal requires _O(n)_ traversal to find the predecessor. With `N` processes, each fork and each exit would scan up to `N` entries. The total cost of creating and destroying `N` processes would grow as _O(n^2)_ instead of _O(n)_.

### Part 3: Complete the Singly-Linked List Header

14. A skeleton header file is provided in your repository at `kernel/slist.h`. It contains the `struct slist_head` definition, function declarations, and all boilerplate (include guards, SPDX license identifier, `#include` directives). Copy it into the kernel source tree:

        cp ~/project-1-*/kernel/slist.h include/linux/slist.h

    Open the file and examine its structure:

        vim include/linux/slist.h

    The struct definition, function declarations, and several macros are already provided. In particular, `SLIST_HEAD_INIT(name)` (the static initializer) and `slist_for_each(pos, head)` (the iteration macro) are already implemented. You need to fill in the implementation logic for:

    * `INIT_SLIST_HEAD()`: an inline function that sets `head->next = head`.
    * `slist_empty()`: an inline function that returns whether the list is empty (i.e., the head's `next` points back to itself).

    Study the provided `SLIST_HEAD_INIT` and `slist_for_each` to understand the circular list convention: an empty list points to itself, and iteration walks from `head->next` until it reaches `head` again, the same convention as `LIST_HEAD_INIT` and `list_for_each` for the doubly-linked list.

    The remaining function declarations (`slist_add_tail`, `slist_del`, `slist_replace`) are already present and do not need changes. Their implementations go in `slist.c` (next step).

### Part 4: Complete the Singly-Linked List Implementation

15. A skeleton source file is provided in your repository at `kernel/slist.c`. It contains the function signatures, `#include` directives, and `EXPORT_SYMBOL` calls. Copy it into the kernel source tree:

        cp ~/project-1-*/kernel/slist.c kernel/slist.c

    Open the file and fill in the function bodies:

        vim kernel/slist.c

    You need to implement:

    * `slist_add_tail(struct slist_head *new, struct slist_head *head)`: traverse the circular list from `head` until you find the node whose `next` is `head` (the tail), then insert `new` between the tail and the head. This is an _O(n)_ operation.
    * `slist_del(struct slist_head *entry, struct slist_head *head)`: traverse from `head`, find the node whose `next` points to `entry`, and unlink `entry` by setting `predecessor->next = entry->next`. Do not modify `entry->next` after unlinking, as other parts of the kernel may still be reading through it under RCU. This is an _O(n)_ operation.
    * `slist_replace(struct slist_head *old, struct slist_head *new, struct slist_head *head)`: find `old` in the circular list, then replace it with `new` by setting `predecessor->next = new` and `new->next = old->next`. This is needed by `de_thread` in `fs/exec.c`.

    The `EXPORT_SYMBOL` calls after each function are already in place.

### Part 5: Add the Kernel Configuration Option

16. Open `init/Kconfig` and add a new configuration entry at the end of the file.

        vim init/Kconfig

    Add the following block:

        config SINGLY_LINKED_TASKS
        	bool "Use singly-linked list for task management (EXPERIMENTAL)"
        	default n
        	help
        	  This option replaces the doubly-linked process list with a
        	  singly-linked list, saving 8 bytes per process. When enabled,
        	  process creation uses O(n) tail insertion and process exit uses
        	  O(n) traversal removal, instead of the O(1) doubly-linked list
        	  operations.

        	  WARNING: Enabling this will degrade process fork/exit performance.

        	  If unsure, say N.

    Be careful with indentation. Kconfig uses a single tab for the option keyword and a tab followed by two spaces for the help text body.

### Part 6: Modify Existing Kernel Files

17. Open `include/linux/sched.h`. Add a conditional include for your new header and replace the type of the `tasks` field.

        vim include/linux/sched.h

    Near the other `#include` directives (for example, after `#include <linux/rv.h>`), add:

        #ifdef CONFIG_SINGLY_LINKED_TASKS
        #include <linux/slist.h>
        #endif

    Inside `struct task_struct`, find the line `struct list_head tasks;` and wrap it in a conditional so the field type changes when the option is enabled:

        #ifdef CONFIG_SINGLY_LINKED_TASKS
        	struct slist_head		tasks;
        #else
        	struct list_head		tasks;
        #endif

    The field name stays `tasks` in both cases. Only the type changes.

18. Open `include/linux/sched/signal.h`. Wrap the `tasklist_empty()` and `next_task()` macros in a conditional so they use singly-linked equivalents when the option is enabled.

        vim include/linux/sched/signal.h

    Find the existing `tasklist_empty` and `next_task` macros and replace them with:

        #ifdef CONFIG_SINGLY_LINKED_TASKS
        #define tasklist_empty() \
        	slist_empty(&init_task.tasks)

        #define next_task(p) \
        	container_of((p)->tasks.next, struct task_struct, tasks)
        #else
        #define tasklist_empty() \
        	list_empty(&init_task.tasks)

        #define next_task(p) \
        	list_entry_rcu((p)->tasks.next, struct task_struct, tasks)
        #endif

    The `for_each_process` macro does not need changes because it uses `next_task`, which we just redefined. The circular topology means the loop still terminates when it wraps back to `init_task`.

19. Open `kernel/fork.c`. In the `copy_process()` function, find the line `list_add_tail_rcu(&p->tasks, &init_task.tasks);` and replace it with a conditional:

        vim kernel/fork.c

    Replace that line with:

        #ifdef CONFIG_SINGLY_LINKED_TASKS
        			slist_add_tail(&p->tasks, &init_task.tasks);
        #else
        			list_add_tail_rcu(&p->tasks, &init_task.tasks);
        #endif

    This is the first sabotage point. Every time a process is forked, `slist_add_tail()` will traverse the entire circular list to find the tail, an _O(n)_ operation.

20. Open `kernel/exit.c`. In the `__unhash_process()` function, find the line `list_del_rcu(&p->tasks);` and replace it with a conditional:

        vim kernel/exit.c

    Replace that line with:

        #ifdef CONFIG_SINGLY_LINKED_TASKS
        		slist_del(&p->tasks, &init_task.tasks);
        #else
        		list_del_rcu(&p->tasks);
        #endif

    This is the second sabotage point. Every time a process exits, `slist_del()` will traverse the entire circular list to find the predecessor, an _O(n)_ operation.

21. Open `fs/exec.c`. In the `de_thread()` function, find the line `list_replace_rcu(&leader->tasks, &tsk->tasks);` and replace it with a conditional:

        vim fs/exec.c

    Replace that line with:

        #ifdef CONFIG_SINGLY_LINKED_TASKS
        		slist_replace(&leader->tasks, &tsk->tasks, &init_task.tasks);
        #else
        		list_replace_rcu(&leader->tasks, &tsk->tasks);
        #endif

22. Open `init/init_task.c`. Find the `init_task` structure definition and replace the `.tasks` initializer with a conditional:

        vim init/init_task.c

    Replace the line `.tasks = LIST_HEAD_INIT(init_task.tasks),` with:

        #ifdef CONFIG_SINGLY_LINKED_TASKS
        	.tasks		= SLIST_HEAD_INIT(init_task.tasks),
        #else
        	.tasks		= LIST_HEAD_INIT(init_task.tasks),
        #endif

23. Open `kernel/cgroup/cgroup.c`. In the `cgroup_init_subsys()` function, find the line `BUG_ON(!list_empty(&init_task.tasks));` and replace it with a conditional:

        vim kernel/cgroup/cgroup.c

    Replace that line with:

        #ifdef CONFIG_SINGLY_LINKED_TASKS
        	BUG_ON(!slist_empty(&init_task.tasks));
        #else
        	BUG_ON(!list_empty(&init_task.tasks));
        #endif

24. Open `kernel/Makefile`. Add the build rule for `slist.c` when the configuration option is enabled.

        vim kernel/Makefile

    Add the following line alongside the other `obj-$(CONFIG_...)` entries:

        obj-$(CONFIG_SINGLY_LINKED_TASKS) += slist.o

### Part 7: Build and Test the Stock Kernel

25. Create a second copy of the kernel source tree for the sabotaged kernel. Having separate trees for each configuration avoids rebuilding when switching between them.

        cp -r ~/linux-6.8.0-94 ~/linux-6.8.0-94-singly

    Build the stock kernel using `virtme-ng`. The `vng --build` command auto-generates a minimal `.config` and compiles the kernel. Since `CONFIG_SINGLY_LINKED_TASKS` defaults to `n`, the stock kernel is built automatically.

        cd ~/linux-6.8.0-94
        vng --build

    The `ccache` utility is configured on the server to speed up repeated compilations.

26. Boot the stock kernel and verify that it works. The `--memory` flag gives the virtual machine enough RAM to handle large numbers of processes during benchmarking.

        vng --memory 4G -- uname -r

    You should see the kernel version string printed (e.g. `6.8.12-virtme`). The kernel should boot and shut down cleanly.

### Part 8: Build and Test the Sabotaged Kernel

27. Build the sabotaged kernel in the second tree. The `--kconfig` command generates a `.config` from scratch, and `--configitem` overrides a specific configuration option. Then `--build` compiles the kernel.

        cd ~/linux-6.8.0-94-singly
        vng --kconfig --configitem CONFIG_SINGLY_LINKED_TASKS=y
        vng --build

28. Boot the sabotaged kernel and verify that it works.

        vng --memory 4G -- uname -r

29. Verify that your singly-linked list functions are compiled into the kernel by checking the symbol table.

        vng --memory 4G -- grep slist /proc/kallsyms

    You should see lines showing `slist_add_tail`, `slist_del`, and `slist_replace` symbols.

### Part 9: Generate the Patch

30. Go to your kernel source directory and generate a patch containing all your modifications to existing kernel files.

        cd ~/linux-6.8.0-94
        git diff > ~/project-1-*/kernel/changes.patch

    This captures the modifications to `sched.h`, `sched/signal.h`, `fork.c`, `exit.c`, `exec.c`, `init_task.c`, `cgroup.c`, `Kconfig`, and `kernel/Makefile`. It does *not* include the new files (`slist.h`, `slist.c`); those are submitted separately.

    Verify the patch looks correct:

        cat ~/project-1-*/kernel/changes.patch

    It should show unified diff hunks for each modified file.

### Part 10: Compile the Benchmark

31. A benchmark program is provided at `benchmark/fork_exit_bench.c`. It forks `N` child processes, each running `cat` (which prints 'hello, world' then blocks on stdin), then triggers a mass exit by closing the shared pipe. It measures two phases separately to isolate kernel overhead:

    * Fork phase: N `fork()` calls from the parent's perspective. Each `fork()` enters the kernel's `copy_process()`, which calls `slist_add_tail()` on the sabotaged kernel instead of `list_add_tail_rcu()`. The child's `exec()` runs asynchronously and is not measured.
    * Exit phase: Closing the shared pipe (triggering `EOF` for all cats), then `waitpid()` for each child in reverse order (last forked first). Each `waitpid()` triggers `release_task()`, which calls `slist_del()` on the sabotaged kernel instead of `list_del_rcu()`. Reverse order is deliberate: `slist_add_tail()` builds the list as init->pid[0]->pid[1]->...->pid[N-1], so deleting from the tail forces `slist_del()` to traverse the entire list to find the predecessor, requiring a full _O(n)_ scan each time. Forward-order deletion would always remove from the head, making `slist_del()` effectively _O(1)_ and hiding the cost.

    The exec overhead (loading `cat`, the dynamic linker, shared libraries, page faults) happens between the two phases and is deliberately excluded. This isolates the kernel's process creation and destruction cost, which is where the singly-linked list overhead lives. Compile it:

        cd ~/project-1-*/benchmark
        make

### Part 11: Run the Benchmarks

All benchmark and profiling runs use a single-vCPU VM pinned to one physical core. This eliminates cross-core scheduling noise and ensures that the singly-linked list overhead is fully visible, especially for `slist_del()`, which would otherwise be diluted by concurrent process teardowns across multiple cores. `--cpus 1` limits the VM to one virtual CPU, and `taskset -c 0` pins the QEMU process to physical core 0 so it cannot migrate. If the core is currently occupied (check with `htop`), you can use a different one. Use `--memory 8G` so that the VM has enough RAM for the largest process counts.

Each benchmark runs 5 iterations (numbered 0-4). Run 0 is a cold-cache warmup: the first run always pays for page faults, TLB fills, and slab allocator initialization that subsequent runs avoid. The analysis script automatically discards run 0 and uses only runs 1-4 for statistics. This is standard benchmarking practice: always warm up, then measure.

32. Run the benchmarks on the stock kernel (already built in `~/linux-6.8.0-94`). Benchmark output is saved to `$XDG_RUNTIME_DIR`, a per-user temporary directory that avoids collisions with other students on the shared server. If you are working on your own machine and the variable is not set, you can use `/tmp` instead.

        cd ~/linux-6.8.0-94
        taskset -c 0 vng --cpus 1 --memory 8G -- ~/project-1-*/benchmark/run_benchmark.sh stock ~/project-1-*/benchmark/fork_exit_bench > "$XDG_RUNTIME_DIR/stock.csv"

    Alternatively, run the benchmark manually for each process count:

        taskset -c 0 vng --cpus 1 --memory 8G -- ~/project-1-*/benchmark/fork_exit_bench 500 5
        taskset -c 0 vng --cpus 1 --memory 8G -- ~/project-1-*/benchmark/fork_exit_bench 2000 5
        taskset -c 0 vng --cpus 1 --memory 8G -- ~/project-1-*/benchmark/fork_exit_bench 5000 5
        taskset -c 0 vng --cpus 1 --memory 8G -- ~/project-1-*/benchmark/fork_exit_bench 10000 5
        taskset -c 0 vng --cpus 1 --memory 8G -- ~/project-1-*/benchmark/fork_exit_bench 20000 5

33. Run the same benchmarks on the sabotaged kernel (already built in `~/linux-6.8.0-94-singly`).

        cd ~/linux-6.8.0-94-singly
        taskset -c 0 vng --cpus 1 --memory 8G -- ~/project-1-*/benchmark/run_benchmark.sh singly ~/project-1-*/benchmark/fork_exit_bench > "$XDG_RUNTIME_DIR/singly.csv"

### Part 12: Profile with perf

34. The `perf` tool lets you see exactly where the CPU spends its time inside the kernel. Because the custom kernel's version (`6.8.12-virtme`) does not match the host, you need to use a version-specific `perf` binary. Find it:

        ls /usr/lib/linux-tools/*/perf

    Pick the most recent one and save the path in a variable, for example:

        PERF=/usr/lib/linux-tools/6.8.0-94-generic/perf

    The exact version number on the server may differ from this example.

35. Switch to the sabotaged tree and run `perf stat` on the benchmark. `perf stat` counts hardware and software events across the entire program:

        cd ~/linux-6.8.0-94-singly
        taskset -c 0 vng --cpus 1 --memory 4G -- $PERF stat -e task-clock,cycles,instructions,context-switches \
            ~/project-1-*/benchmark/fork_exit_bench 5000 1

    This prints aggregate counters: total CPU time (`task-clock`), hardware `cycles`, retired `instructions`, and `context-switches`. Compare the numbers with the stock kernel to see the overhead.

36. Still in the sabotaged tree, use `perf record` to capture a call-graph profile, then `perf report` to display it:

        taskset -c 0 vng --cpus 1 --memory 4G -- bash -c                                             \
            "$PERF record -g -o /tmp/perf.data $HOME/project-1-*/benchmark/fork_exit_bench 5000 1 && \
             echo '=== Call Graph (top) ===' &&                   \
             $PERF report --stdio -i /tmp/perf.data | head -80 && \
             echo '=== slist functions ===' &&                    \
             $PERF report --stdio -i /tmp/perf.data | grep -E 'slist_|Overhead|Command'"

    The call graph section will be dominated by dynamic linker and exec overhead (which runs for each of the 5000 child processes). The `=== slist functions ===` section at the end specifically filters for `slist_add_tail` and `slist_del`. They should appear with a non-trivial percentage of CPU overhead. This is direct evidence that the singly-linked list traversals are consuming CPU time during fork and exit.

37. Switch to the stock tree and repeat the profiling:

        cd ~/linux-6.8.0-94
        taskset -c 0 vng --cpus 1 --memory 4G -- bash -c                                             \
            "$PERF record -g -o /tmp/perf.data $HOME/project-1-*/benchmark/fork_exit_bench 5000 1 && \
             $PERF report --stdio -i /tmp/perf.data | grep -i slist || echo 'No slist functions found.'"

    On the stock kernel, `slist_add_tail` and `slist_del` should not appear at all because the code is compiled out by `#ifdef CONFIG_SINGLY_LINKED_TASKS`.

### Part 13: Generate Results

38. Use the provided analysis script to generate the summary CSV and scaling plot.

        cd ~/project-1-*
        python3 benchmark/plot_results.py "$XDG_RUNTIME_DIR/stock.csv" "$XDG_RUNTIME_DIR/singly.csv" results/

    This produces:

    * `results/exit_latency.csv`: a summary table with means, ratios, and statistical tests.
    * `results/scaling_curve.png`: a plot comparing the two kernels.

39. Examine the results. Because the benchmark isolates kernel overhead (excluding exec), the sabotaged kernel should show significantly higher `fork` + `exit` times, especially at larger process counts. The slowdown ratio should increase with `N`, confirming the _O(n^2)_ vs _O(n)_ scaling difference caused by the singly-linked list replacement. The `perf` profile confirms where the extra cycles go: `slist_add_tail` and `slist_del`.

### Part 14: Submit

40. Copy your completed files back into your project repository:

        cp ~/linux-6.8.0-94/include/linux/slist.h ~/project-1-*/kernel/slist.h
        cp ~/linux-6.8.0-94/kernel/slist.c ~/project-1-*/kernel/slist.c

41. Verify your repository structure:

        project-1-*/
        ├── kernel/
        │   ├── slist.h
        │   ├── slist.c
        │   └── changes.patch
        └── results/
            ├── exit_latency.csv
            └── scaling_curve.png

42. Commit and push your changes.

        cd ~/project-1-*
        git add kernel/slist.h kernel/slist.c kernel/changes.patch
        git add results/exit_latency.csv results/scaling_curve.png
        git commit -m "Finish Project 1: Hello, Slow World"
        git push

43. Go to the GitHub Actions page for your repository and verify that the automated grader passes all checks. If any gate fails, read the error output, fix the issue, and push again.

44. Submit the URL of your successful commit on GitHub to our course [LMS](https://ecourse.auca.kg/course/view.php?id=7222).

## Deadlines

Refer to the course LMS (e-Courses) for information about the deadline.
