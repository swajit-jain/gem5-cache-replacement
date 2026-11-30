#include <stdio.h>
#include <stdlib.h>

#define ROWS 128
#define COLS 64             // row size = 256B, fits in cache
#define ITER 100

int main() {
    int *matrix = (int*)malloc(ROWS * COLS * sizeof(int));
    int *accum = (int*)malloc(COLS * sizeof(int));

    for (int i = 0; i < ROWS * COLS; i++) matrix[i] = i % 100;
    for (int i = 0; i < COLS; i++) accum[i] = 0;

    long long sum = 0;

    for (int it = 0; it < ITER; it++) {
        // Reset accumulator
        for (int i = 0; i < COLS; i++) accum[i] = 0;

        // Stream through matrix rows, accumulate into small buffer
        // accum[] is hot (reused every row), matrix[] streams cold
        for (int r = 0; r < ROWS; r++) {
            for (int c = 0; c < COLS; c++) {
                accum[c] += matrix[r * COLS + c];
            }
        }

        for (int i = 0; i < COLS; i++) sum += accum[i];
    }

    printf("Sum = %lld\n", sum);
    free(matrix);
    free(accum);
    return 0;
}
