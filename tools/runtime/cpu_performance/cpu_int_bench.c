#define _GNU_SOURCE
#include <errno.h>
#include <inttypes.h>
#include <pthread.h>
#include <sched.h>
#include <signal.h>
#include <stdint.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <time.h>
#include <unistd.h>

#define MAX_WORKERS 8
#define BATCH_UNITS 128
#define MIX_ROUNDS 64
#define NS_PER_SEC UINT64_C(1000000000)

struct run_context {
    pthread_mutex_t lock;
    pthread_cond_t cond;
    unsigned ready;
    int go;
    int abort;
    int error;
    char error_text[160];
    uint64_t start_ns;
    uint64_t end_ns;
    unsigned duration_s;
    unsigned rows;
};

struct worker_arg {
    struct run_context *run;
    unsigned index;
    int cpu;
};

static volatile sig_atomic_t stop_requested = 0;

static void on_signal(int signo) {
    (void)signo;
    stop_requested = 1;
}

static uint64_t monotonic_ns(void) {
    struct timespec ts;
    if (clock_gettime(CLOCK_MONOTONIC, &ts) != 0) {
        perror("clock_gettime");
        exit(70);
    }
    return (uint64_t)ts.tv_sec * NS_PER_SEC + (uint64_t)ts.tv_nsec;
}

static uint64_t mix64(uint64_t x) {
    x ^= x >> 30;
    x *= UINT64_C(0xbf58476d1ce4e5b9);
    x ^= x >> 27;
    x *= UINT64_C(0x94d049bb133111eb);
    x ^= x >> 31;
    return x;
}

static int parse_uint(const char *s, unsigned *out) {
    char *end = NULL;
    errno = 0;
    unsigned long value = strtoul(s, &end, 10);
    if (errno || end == s || *end != '\0' || value > 1000000UL)
        return -1;
    *out = (unsigned)value;
    return 0;
}

static int parse_cpus(const char *text, int *cpus, unsigned expected) {
    char *copy = strdup(text);
    if (!copy)
        return -1;
    unsigned count = 0;
    char *save = NULL;
    for (char *token = strtok_r(copy, ",", &save); token;
         token = strtok_r(NULL, ",", &save)) {
        unsigned cpu;
        if (parse_uint(token, &cpu) != 0 || cpu >= CPU_SETSIZE || count >= expected) {
            free(copy);
            return -1;
        }
        for (unsigned i = 0; i < count; ++i) {
            if (cpus[i] == (int)cpu) {
                free(copy);
                return -1;
            }
        }
        cpus[count++] = (int)cpu;
    }
    free(copy);
    return count == expected ? 0 : -1;
}

static void print_sample(struct worker_arg *arg, unsigned elapsed_s,
                         double interval_s, uint64_t units, uint64_t checksum) {
    struct run_context *run = arg->run;
    pthread_mutex_lock(&run->lock);
    printf("%u,%.6f,%u,%d,%" PRIu64 ",%016" PRIx64 "\n",
           elapsed_s, interval_s, arg->index, arg->cpu, units, checksum);
    fflush(stdout);
    run->rows++;
    pthread_mutex_unlock(&run->lock);
}

static void *worker_main(void *opaque) {
    struct worker_arg *arg = opaque;
    struct run_context *run = arg->run;
    cpu_set_t set;
    CPU_ZERO(&set);
    CPU_SET(arg->cpu, &set);
    int affinity_rc = pthread_setaffinity_np(pthread_self(), sizeof(set), &set);

    pthread_mutex_lock(&run->lock);
    if (affinity_rc != 0 && !run->error) {
        run->error = affinity_rc;
        snprintf(run->error_text, sizeof(run->error_text),
                 "affinity failed for cpu %d: %s", arg->cpu, strerror(affinity_rc));
    }
    run->ready++;
    pthread_cond_broadcast(&run->cond);
    while (!run->go && !run->abort)
        pthread_cond_wait(&run->cond, &run->lock);
    int abort = run->abort;
    uint64_t start = run->start_ns;
    uint64_t end = run->end_ns;
    pthread_mutex_unlock(&run->lock);
    if (abort)
        return NULL;

    uint64_t window_start = start;
    uint64_t next_tick = start + NS_PER_SEC;
    uint64_t units = 0;
    uint64_t checksum = UINT64_C(0x9e3779b97f4a7c15) ^
                        ((uint64_t)(unsigned)arg->cpu << 32) ^ (uint64_t)arg->index;

    for (;;) {
        for (unsigned batch = 0; batch < BATCH_UNITS; ++batch) {
            if (stop_requested || monotonic_ns() >= end)
                break;
            for (unsigned unit = 0; unit < BATCH_UNITS; ++unit) {
                for (unsigned round = 0; round < MIX_ROUNDS; ++round)
                    checksum = mix64(checksum + UINT64_C(0x9e3779b97f4a7c15) + round);
                units++;
            }
        }

        uint64_t now = monotonic_ns();
        if (now >= next_tick || now >= end || stop_requested) {
            uint64_t delta = now > window_start ? now - window_start : 1;
            uint64_t run_delta = now > start ? now - start : 1;
            unsigned elapsed = (unsigned)(run_delta / NS_PER_SEC);
            if (elapsed == 0)
                elapsed = 1;
            if (now >= end)
                elapsed = run->duration_s;
            print_sample(arg, elapsed, (double)delta / (double)NS_PER_SEC,
                         units, checksum);
            window_start = now;
            units = 0;
            if (now >= end || stop_requested)
                break;
            next_tick = start + ((uint64_t)elapsed + 1) * NS_PER_SEC;
        }
    }
    return NULL;
}

static void usage(const char *name) {
    fprintf(stderr,
            "usage: %s SECONDS CPU,CPU,...\n"
            "SECONDS is 1..900; CPU list must contain 4 or 8 unique CPU IDs.\n", name);
}

int main(int argc, char **argv) {
    const char *cpu_text = NULL;
    unsigned seconds = 0;
    if (argc == 3 && parse_uint(argv[1], &seconds) == 0)
        cpu_text = argv[2];
    unsigned workers = 0;
    if (cpu_text) {
        unsigned commas = 0;
        for (const char *p = cpu_text; *p; ++p)
            if (*p == ',') commas++;
        if (commas == 3) workers = 4;
        if (commas == 7) workers = 8;
    }
    if (!workers || !cpu_text || seconds < 1 || seconds > 900) {
        usage(argv[0]);
        return 64;
    }
    int cpus[MAX_WORKERS] = {0};
    if (parse_cpus(cpu_text, cpus, workers) != 0) {
        fprintf(stderr, "invalid CPU list for selected mode\n");
        return 64;
    }
    long configured = sysconf(_SC_NPROCESSORS_CONF);
    for (unsigned i = 0; i < workers; ++i) {
        if (configured <= cpus[i]) {
            fprintf(stderr, "CPU %d is outside configured CPU range\n", cpus[i]);
            return 64;
        }
    }

    signal(SIGINT, on_signal);
    signal(SIGTERM, on_signal);
    setvbuf(stdout, NULL, _IOLBF, 0);
    const char *mode = workers == 4 ? "single4" : "dual8";
    printf("#META mode=%s requested_seconds=%u workers=%u cpus=%s units=64_round_mix_blocks\n",
           mode, seconds, workers, cpu_text);
    puts("elapsed_s,interval_s,worker_index,cpu,work_units,checksum_hex");

    struct run_context run = {0};
    pthread_mutex_init(&run.lock, NULL);
    pthread_cond_init(&run.cond, NULL);
    run.duration_s = seconds;
    pthread_t threads[MAX_WORKERS];
    struct worker_arg args[MAX_WORKERS];
    unsigned created = 0;
    for (; created < workers; ++created) {
        args[created] = (struct worker_arg){ .run = &run,
                                             .index = created,
                                             .cpu = cpus[created] };
        int rc = pthread_create(&threads[created], NULL, worker_main, &args[created]);
        if (rc != 0) {
            pthread_mutex_lock(&run.lock);
            run.error = rc;
            snprintf(run.error_text, sizeof(run.error_text), "pthread_create: %s", strerror(rc));
            run.abort = 1;
            pthread_cond_broadcast(&run.cond);
            pthread_mutex_unlock(&run.lock);
            break;
        }
    }

    if (created == workers) {
        pthread_mutex_lock(&run.lock);
        while (run.ready < workers)
            pthread_cond_wait(&run.cond, &run.lock);
        if (run.error) {
            run.abort = 1;
        } else {
            run.start_ns = monotonic_ns();
            run.end_ns = run.start_ns + (uint64_t)seconds * NS_PER_SEC;
            run.go = 1;
        }
        pthread_cond_broadcast(&run.cond);
        pthread_mutex_unlock(&run.lock);
    }

    for (unsigned i = 0; i < created; ++i)
        pthread_join(threads[i], NULL);
    if (run.error) {
        fprintf(stderr, "BENCH_ERROR=%s\n", run.error_text);
        printf("#DONE status=error rows=%u\n", run.rows);
        return 1;
    }
    uint64_t elapsed_ns = monotonic_ns() - run.start_ns;
    const char *status = elapsed_ns >= (uint64_t)seconds * NS_PER_SEC && !stop_requested
                             ? "complete" : "interrupted";
    printf("#DONE status=%s elapsed_ms=%" PRIu64 " rows=%u\n",
           status, elapsed_ns / UINT64_C(1000000), run.rows);
    pthread_cond_destroy(&run.cond);
    pthread_mutex_destroy(&run.lock);
    return !strcmp(status, "complete") ? 0 : 2;
}
