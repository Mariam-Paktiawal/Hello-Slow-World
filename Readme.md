COM 274, Linux Kernel Internals: Data Structures for Open Computing
===================================================================
# Project #1: Hello, Slow World

![Linked Lists](.github/assets/title_card.png)

[Sergei Prokofov](https://raw.githubusercontent.com/rachmiroff/images/refs/heads/main/auca/com-274/spring-2026/ll-project/proc.jpg) spent twelve years as a kernel engineer at a major technology company whose name starts with the letter M. He was proud of the operating system he helped build, until the higher-ups decided that every square inch of it should be powered by AI. An AI assistant that rearranges your desktop icons 'for productivity.' A chatbot that reads your emails 'to help you stay organized.' A kernel-level telemetry daemon that predicts which applications you _might_ want to open next and preloads them, burning through half your RAM before breakfast.

The user exodus was swift. Forums lit up with migration guides. 'I switched to Linux and my laptop battery lasts twice as long,' they wrote. 'My computer finally does what I tell it to.' Sergei watched the market share numbers tick down, quarter after quarter, and something inside him snapped. Linux is open source. Anyone can contribute. And Sergei knows how kernels work. Better than most. His plan is elegant in its simplicity. The Linux kernel tracks every running process in a doubly-linked list (`task_struct.tasks`). When a process is created, it is added in _O(1)_ time; when it exits, `list_del_rcu()` removes it in _O(1)_ time. Both are constant-time operations because a doubly-linked list node knows both its predecessor and its successor. What if Sergei replaced the doubly-linked list with a singly-linked one? Without a `prev` pointer, inserting at the tail requires _O(n)_ traversal to find the end, and removing a node requires _O(n)_ traversal to find the predecessor. Both fork and exit become _O(n)_ per operation, so the total cost of creating and destroying `N` processes grows as _O(n^2)_. He would pitch the patch as a 'memory optimization' that saves whole (!) 8 bytes per process by eliminating one pointer. For a desktop running 200 processes, nobody would notice. For a server managing 10000, the fork and exit paths would become bottlenecks. For a container host spinning up and tearing down thousands of microservices per second, it would be catastrophic.

Your mission is to step into Sergei's shoes. Implement his sabotage patch behind a `CONFIG_SINGLY_LINKED_TASKS` kernel configuration option. Build both the stock and sabotaged kernels. Measure the damage. Produce the evidence.

In this work, you will

* Learn how the Linux kernel represents a running process in memory.
* Learn how the Linux kernel manages multiple processes using linked lists.
* Understand the real-world performance implications of data structure choices.
* Learn to write kernel-compatible C code following [kernel coding style](https://www.kernel.org/doc/html/v6.4/process/coding-style.html).
* Learn to modify core kernel data structures, subsystems, and processes.
* Learn to add kernel configuration options (`CONFIG_*`) for A/B comparison.
* Learn to use `virtme-ng` for rapid kernel development and testing.
* Learn to generate and apply kernel patches with Git.
* Learn to benchmark and measure kernel performance with `perf`.
* Learn to perform basic statistical analysis of performance data.

## Required Tools

All tools are pre-installed on the course server. You will need:

* An SSH client to connect to the [server](https://github.com/auca/com.274/blob/main/Other/Development_Environment.md).

## What to Do

Follow the detailed step-by-step instructions in the [Instructions.md](Instructions.md) file. The goal is to:

1. Complete the provided singly-linked list data structure skeleton for the Linux kernel.
2. Add a `CONFIG_SINGLY_LINKED_TASKS` option to the kernel.
3. Modify the kernel's process creation (`fork`) and exit paths to use the singly-linked list when the option is enabled.
4. Build both the stock kernel (option disabled) and the sabotaged kernel (option enabled).
5. Run benchmarks on both kernels and produce a performance comparison.

### What to Submit

Place the following files in your project repository:

* `kernel/slist.h`: your completed singly-linked list header file.
* `kernel/slist.c`: your completed singly-linked list implementation.
* `kernel/changes.patch`: a unified diff of all modifications to existing kernel files, generated with `git diff`.
* `results/exit_latency.csv`: performance measurement data.
* `results/scaling_curve.png`: a plot showing performance scaling.

Commit and push your changes. Then check the GitHub Actions page to confirm that your commit passes the automated grader checks. Before the deadline, submit a URL pointing to a successful commit on GitHub to the course [LMS](https://ecourse.auca.kg/course/view.php?id=7222) (e-Courses). Remember that passing the GitHub Actions check alone is not enough to earn your points—you must also submit proof in the form of a URL pointing to the commit that passes these checks. The URL must include the commit hash, which serves as cryptographic proof that the repository history was not changed after the deadline. Aside from following the correct submission procedures, your code, patches to the kernel, benchmarking results, and the diagram with performance scaling must all be correct.

## Deadline

Refer to the course [LMS](https://ecourse.auca.kg/course/view.php?id=7222) for information about the deadline.

## Additional Information

### Web Resources

* [Linux Cross Reference](https://elixir.bootlin.com/linux/v6.8/source)
* [Kernel Linked List API](https://www.kernel.org/doc/html/latest/core-api/kernel-api.html)
* [virtme-ng Documentation](https://github.com/arighi/virtme-ng)

### Documentation

    man 2 fork
    man 2 wait
    man 2 exit
    man 2 kill
    man 7 signal

### Books

* _Understanding the Linux Kernel, Third Edition by Daniel P. Bovet and Marco Cesati_
* _Linux Kernel Development, Third Edition by Robert Love_
