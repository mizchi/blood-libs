// Native libpng baseline. Input and output files stay outside timed loops.
#include <png.h>
#include <stdint.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <time.h>

static void check(int ok) {
    if (!ok) {
        fputs("libpng comparison failed\n", stderr);
        exit(1);
    }
}

static uint64_t now(void) {
    struct timespec t;
    check(clock_gettime(CLOCK_MONOTONIC, &t) == 0);
    return (uint64_t)t.tv_sec * 1000000000 + t.tv_nsec;
}

static void *decode(const void *source, size_t n, png_image *image) {
    *image = (png_image){.version = PNG_IMAGE_VERSION};
    check(png_image_begin_read_from_memory(image, source, n));
    image->format = PNG_FORMAT_RGBA;
    void *pixels = malloc(PNG_IMAGE_SIZE(*image));
    check(pixels && png_image_finish_read(image, NULL, pixels, 0, NULL));
    return pixels;
}

static void *encode(const void *pixels, png_image info, size_t *size) {
    png_image out = {.version = PNG_IMAGE_VERSION, .format = PNG_FORMAT_RGBA,
                     .width = info.width, .height = info.height};
    *size = PNG_IMAGE_PNG_SIZE_MAX(out);
    void *png = malloc(*size);
    check(png && png_image_write_to_memory(&out, png, size, 0, pixels, 0, NULL));
    png_image_free(&out);
    return png;
}

static void save(const char *path, const void *data, size_t n) {
    FILE *f = fopen(path, "wb");
    check(f && fwrite(data, 1, n, f) == n && fclose(f) == 0);
}

int main(int argc, char **argv) {
    check(argc == 5);
    FILE *f = fopen(argv[2], "rb");
    check(f && fseek(f, 0, SEEK_END) == 0);
    long n = ftell(f);
    check(n > 0);
    rewind(f);
    void *source = malloc(n);
    check(source && fread(source, 1, n, f) == (size_t)n && fclose(f) == 0);
    png_image info;
    void *pixels = decode(source, n, &info);
    size_t size;
    void *out = encode(pixels, info, &size);
    save(argv[3], pixels, PNG_IMAGE_SIZE(info));
    save(argv[4], out, size);
    free(out);
    if (!strcmp(argv[1], "bench")) {
        for (int write = 0; write < 2; write++) {
            int iters = 1;
            for (int batch = -3; batch < 15; ) {
                uint64_t t = now();
                for (int i = 0; i < iters; i++) {
                    if (write) {
                        free(encode(pixels, info, &size));
                    } else {
                        png_image img;
                        free(decode(source, n, &img));
                        png_image_free(&img);
                    }
                }
                uint64_t elapsed = now() - t;
                if (batch == -3 && elapsed < 5000000) {
                    iters *= 2;
                    continue;
                }
                if (batch == 0) printf("libpng.%s %d", write ? "encode" : "decode", iters);
                if (batch >= 0) printf(" %llu", (unsigned long long)elapsed);
                batch++;
            }
            putchar('\n');
        }
    }
    png_image_free(&info);
    free(pixels);
    free(source);
    return 0;
}
