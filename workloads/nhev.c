#include <stdio.h>
#include <stdlib.h>

#define HOT_SIZE 128        // ~512B — fits comfortably, will be reused
#define COLD_SIZE 2048      // ~8KB — causes pollution
#define STRIDE 4
#define ITER 300

int main() {
    int *hot = (int*)malloc(HOT_SIZE * sizeof(int));
    int *cold = (int*)malloc(COLD_SIZE * sizeof(int));

    for (int i = 0; i < HOT_SIZE; i++) hot[i] = i;
    for (int i = 0; i < COLD_SIZE; i++) cold[i] = i;

    long long sum = 0;

    for (int it = 0; it < ITER; it++) {

        // Hot data — reused heavily
        for (int rep = 0; rep < 5; rep++) {
            for (int i = 0; i < HOT_SIZE; i += STRIDE) {
                sum += hot[i];
            }
        }

        // Cold data — pollution, strided
        for (int i = 0; i < COLD_SIZE; i += STRIDE) {
            sum += cold[i];
        }
    }

    printf("Sum = %lld\n", sum);
    free(hot);
    free(cold);
    return 0;
}
