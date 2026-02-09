CC     = gcc
CFLAGS = -Wall -Wextra -O2
TARGET = fork_exit_bench

all: $(TARGET)

$(TARGET): fork_exit_bench.c
	$(CC) $(CFLAGS) -o $@ $<

clean:
	rm -f $(TARGET)

.PHONY: all clean
