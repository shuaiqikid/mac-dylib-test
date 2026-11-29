// Minimal load test for a universal PI module on macOS.
//   clang -o loadtest loadtest.c
//   ./loadtest payload/RCAstroSuite-pxm.dylib
//
// A successful dlopen means the slice for the current CPU is structurally
// loadable (no missing hard dependencies, __TEXT size sane).  Missing PI
// symbols usually show up here as "symbol not found" - that is expected
// without the PixInsight host and is still useful information.

#include <stdio.h>
#include <dlfcn.h>

int main(int argc, char **argv)
{
    const char *path = (argc > 1) ? argv[1] : "payload/RCAstroSuite-pxm.dylib";
    printf("loading: %s\n", path);

    void *h = dlopen(path, RTLD_NOW | RTLD_LOCAL);
    if (!h) {
        printf("dlopen FAILED: %s\n", dlerror());
        return 1;
    }
    printf("dlopen OK, handle=%p\n", h);

    const char *names[] = {
        "PixInsightModuleMain",
        "PixInsightModuleInitialize",
        "PixInsightModuleGetInfo",
        "PixInsightModuleVersion",
        NULL
    };
    for (int i = 0; names[i]; i++) {
        void *p = dlsym(h, names[i]);
        printf("dlsym %-32s %s\n", names[i], p ? "FOUND" : "not found");
    }

    dlclose(h);
    printf("done.\n");
    return 0;
}
