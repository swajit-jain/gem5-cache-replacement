#include <stdio.h>
#include <stdlib.h>

#define DATA_SIZE 8192      // large data stream ~32KB
#define HIST_SIZE 64        // small histogram ~256B, stays hot
#define ITER 100

int main() {
    int *data = (int*)malloc(DATA_SIZE * sizeof(int));
    int *hist = (int*)malloc(HIST_SIZE * sizeof(int));

    for (int i = 0; i < DATA_SIZE; i++) data[i] = i % HIST_SIZE;
    for (int i = 0; i < HIST_SIZE; i++) hist[i] = 0;

    long long sum = 0;

    for (int it = 0; it < ITER; it++) {
        // Stream through large data, update small histogram
        // hist is hot (reused constantly), data is cold stream
        for (int i = 0; i < DATA_SIZE; i++) {
            hist[data[i]]++;
        }
        // Read histogram to prevent optimization
        for (int i = 0; i < HIST_SIZE; i++) {
            sum += hist[i];
        }
        // Reset histogram
        for (int i = 0; i < HIST_SIZE; i++) hist[i] = 0;
    }

    printf("Sum = %lld\n", sum);
    free(data);
    free(hist);
    return 0;
}
