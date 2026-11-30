#include <stdio.h>
#include <stdlib.h>

#define HOT_SIZE 256        // ~1KB
#define STREAM_SIZE 2048    // ~8KB — 4x the 2 kB L1 data cache
#define ITER 50             // low iteration count

int main() {
    int *hot = (int*)malloc(HOT_SIZE * sizeof(int));
    int *stream = (int*)malloc(STREAM_SIZE * sizeof(int));

    for (int i = 0; i < HOT_SIZE; i++) hot[i] = i;
    for (int i = 0; i < STREAM_SIZE; i++) stream[i] = i;

    long long sum = 0;

    for (int it = 0; it < ITER; it++) {
        for (int i = 0; i < STREAM_SIZE; i++) {
            sum += stream[i];
            sum += hot[i % HOT_SIZE];
        }
    }

    printf("Sum = %lld\n", sum);
    free(hot);
    free(stream);
    return 0;
}
