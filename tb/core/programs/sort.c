// Sorts an array from smallest to largest with bubble sort.

int numbers[6] = {5, -3, 9, 0, -8, 2};

// Swap two values in memory. a and b are the addresses of the values.
void swap(int *a, int *b) {
    int old_a = *a;       // remember the value at a
    *a = *b;                   // the value at a becomes the value at b
    *b = old_a;                   // the value at b becomes the old value at a
}

// Sort the array. Returns how many swaps were needed.
int bubble_sort(int *array, int length) {
    int swaps = 0;
    for (int end = length - 1; end > 0; end--) {
        for (int i = 0; i < end; i++) {
            if (array[i] > array[i + 1]) {      // wrong order?
                swap(&array[i], &array[i + 1]);
                swaps++;
            }
        }
    }
    return swaps;
}

int main(void) {
    return bubble_sort(numbers, 6);
}
