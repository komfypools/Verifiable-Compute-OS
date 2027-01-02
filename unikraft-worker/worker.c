#include <stdio.h>
#include <unistd.h>

/*
 * Minimal persistent Xen PV guest used to qualify boot and teardown.
 * This is intentionally idle: no task protocol or untrusted code execution.
 */
int main(void)
{
    puts("VCOS_WORKER_READY protocol=1");
    fflush(stdout);

    /* Stay alive after readiness so Dom0 can verify a running domain before
       exercising the destroy path. sleep() avoids a busy-spin test guest. */
    for (;;) {
        (void)sleep(1);
    }
}
