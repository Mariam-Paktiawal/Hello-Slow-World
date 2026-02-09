/*
 * fork_exit_bench.c: `fork`/`exit` latency benchmark
 *
 * Forks N children, each running `cat`. Every child feeds
 * "hello, world" to `cat` through a pipe, then blocks on standard
 * input. Triggers mass exit by closing the shared pipe. Measures
 * `fork` and `exit` phases separately, excluding the `exec` overhead.
 * Child stdout is redirected to `/dev/null` so the messages do not
 * flood the console or interfere with CSV output at large N.
 *
 * Usage: ./fork_exit_bench <num_processes> [num_runs]
 * Output: n,run,fork_us,exit_us
 */

#define _GNU_SOURCE
#include <stdio.h>
#include <stdlib.h>
#include <unistd.h>
#include <fcntl.h>
#include <sys/wait.h>
#include <sys/time.h>
#include <signal.h>
#include <errno.h>

static long elapsed_us(struct timeval *start, struct timeval *end)
{
    return (end->tv_sec - start->tv_sec) * 1000000L + (end->tv_usec - start->tv_usec);
}

int main(int argc, char *argv[])
{
    if (argc < 2) {
        fprintf(stderr, "Usage: %s <num_processes> [num_runs]\n", argv[0]);

        return 1;
    }

    int n = atoi(argv[1]);
    int runs = (argc > 2) ? atoi(argv[2]) : 5;

    if (n <= 0 || runs <= 0) {
        fprintf(stderr, "Error: arguments must be positive integers.\n");

        return 1;
    }

    for (int run = 0; run < runs; run++) {
        pid_t *pids = calloc(n, sizeof(pid_t));
        if (!pids) {
            perror("failed to allocate pid array");

            return 1;
        }

        int blockfd[2], readyfd[2];
        if (pipe2(blockfd, O_CLOEXEC) < 0 ||
                pipe2(readyfd, O_CLOEXEC) < 0) {
            perror("failed to create pipes");
            free(pids);

            return 1;
        }

        struct timeval fork_start, fork_end, exit_start, exit_end;
        gettimeofday(&fork_start, NULL);
        {
            int forked = 0;
            for (int i = 0; i < n; i++) {
                pids[i] = fork();
                if (pids[i] < 0) {
                    perror("fork failed");
                    for (int j = 0; j < forked; j++) {
                        kill(pids[j], SIGKILL);
                    }
                    for (int j = 0; j < forked; j++) {
                        waitpid(pids[j], NULL, 0);
                    }
                    close(blockfd[0]);
                    close(blockfd[1]);
                    close(readyfd[0]);
                    close(readyfd[1]);
                    free(pids);
                    return 1;
                }
                if (pids[i] == 0) {
                    close(readyfd[0]);

                    int msgpipe[2];
                    if (pipe(msgpipe) < 0)
                        _exit(127);
                    if (write(msgpipe[1], "hello, world\n", 13) < 0)
                        _exit(127);
                    close(msgpipe[1]);

                    char fd_path[32];
                    snprintf(fd_path, sizeof(fd_path), "/dev/fd/%d", msgpipe[0]);

                    if (blockfd[0] != STDIN_FILENO) {
                        dup2(blockfd[0], STDIN_FILENO);
                        close(blockfd[0]);
                    }
                    int devnull = open("/dev/null", O_WRONLY);
                    if (devnull >= 0) {
                        dup2(devnull, STDOUT_FILENO);
                        close(devnull);
                    }
                    execlp("cat", "cat", fd_path, "-", (char *) NULL);
                    _exit(127);
                }
                forked++;
            }
        }
        gettimeofday(&fork_end, NULL);

        close(blockfd[0]);
        close(readyfd[1]);
        {
            char buf;
            while (read(readyfd[0], &buf, 1) == -1 && errno == EINTR) {
                ;
            }
        }
        close(readyfd[0]);

        gettimeofday(&exit_start, NULL);
        {
            close(blockfd[1]);

            for (int i = n - 1; i >= 0; i--) {
                waitpid(pids[i], NULL, 0);
            }
        }
        gettimeofday(&exit_end, NULL);

        printf("%d,%d,%ld,%ld\n", n, run, elapsed_us(&fork_start, &fork_end), elapsed_us(&exit_start, &exit_end));
        fflush(stdout);

        free(pids);
    }

    return 0;
}
