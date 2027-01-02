#include <stdio.h>
#include <uk/sched.h>

/*
 * Minimal persistent Xen PV guest used to qualify boot and teardown.
 * This is intentionally idle: no task protocol or untrusted code execution.
 */
int main(void)
{
    puts("VCOS_WORKER_READY protocol=1");
    fflush(stdout);

    /* Unikraft's scheduler sleep blocks this thread instead of busy-spinning. */
    for (;;) {
        uk_sched_thread_sleep(1000000000ULL);
    }
}
