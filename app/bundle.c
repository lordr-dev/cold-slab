/// Where the app's own files are: Contents/Resources inside the .app.
#include <stddef.h>
#include <stdint.h>
#include <string.h>
#ifdef __APPLE__
#include <mach-o/dyld.h>
#include <limits.h>
#include <stdlib.h>
#endif

uint64_t cold_slab_program_path(uint8_t *out, size_t cap) {
#ifdef __APPLE__
    char raw[PATH_MAX], real[PATH_MAX];
    uint32_t n = sizeof raw;
    if (_NSGetExecutablePath(raw, &n) != 0 || !realpath(raw, real)) return 0;
    size_t len = strlen(real);
    if (len > cap) return 0;
    memcpy(out, real, len);
    return len;
#else
    (void)out; (void)cap;
    return 0;
#endif
}
