#include <stdio.h>
#include <stdlib.h>

#define HOT_SIZE 256
#define STREAM_SIZE 2048
#define UNIFORM_SIZE 512
#define PHASES 8
#define ITER 25

int main() {
    int *hot = (int*)malloc(HOT_SIZE * sizeof(int));
    int *stream = (int*)malloc(STREAM_SIZE * sizeof(int));
    int *uniform = (int*)malloc(UNIFORM_SIZE * sizeof(int));

    for (int i = 0; i < HOT_SIZE; i++) hot[i] = i;
    for (int i = 0; i < STREAM_SIZE; i++) stream[i] = i;
    for (int i = 0; i < UNIFORM_SIZE; i++) uniform[i] = i;

    long long sum = 0;

    for (int it = 0; it < ITER; it++) {
        for (int phase = 0; phase < PHASES; phase++) {

            if (phase % 2 == 0) {
                // Phase A — hot/cold interleaved
                for (int i = 0; i < STREAM_SIZE; i++) {
                    sum += stream[i];
                    sum += hot[i % HOT_SIZE];
                }
            } else {
                // Phase B — uniform access
                for (int i = 0; i < UNIFORM_SIZE; i++) {
                    sum += uniform[i];
                }
            }
        }
    }

    printf("Sum = %lld\n", sum);
    free(hot);
    free(stream);
    free(uniform);
    return 0;
}
