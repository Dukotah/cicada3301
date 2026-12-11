/* Lane 156 -- the PHP 5.x range step, executed by a C compiler instead of trusted to a transcription.
 *
 * The macro below is copied verbatim from ext/standard/php_rand.h at tag PHP-5.6 (fetched 2026-12-11):
 *
 *     #define RAND_RANGE(__n, __min, __max, __tmax) \
 *         (__n) = (__min) + (long) ((double) ( (double) (__max) - (__min) + 1.0) * ((__n) / ((__tmax) + 1.0)))
 *     #define PHP_MT_RAND_MAX ((long) (0x7FFFFFFF))
 *
 * and ext/standard/rand.c does `number = (long) (php_mt_rand(TSRMLS_C) >> 1);` before applying it, so the input is
 * a 31-bit draw.  This program applies that exact expression to values read on stdin so the floating-point step is
 * evaluated by the same class of arithmetic PHP used, not by numpy.
 *
 * build: gcc -O2 -o php_randrange php_randrange.c
 * use:   printf '1178568022\n' | ./php_randrange
 */
#include <stdio.h>

#define RAND_RANGE(__n, __min, __max, __tmax) \
    (__n) = (__min) + (long) ((double) ( (double) (__max) - (__min) + 1.0) * ((__n) / ((__tmax) + 1.0)))

#define PHP_MT_RAND_MAX ((long) (0x7FFFFFFF))

int main(void)
{
    long n;
    while (scanf("%ld", &n) == 1) {
        long number = n;
        RAND_RANGE(number, 0, 28, PHP_MT_RAND_MAX);
        printf("%ld\n", number);
    }
    return 0;
}
