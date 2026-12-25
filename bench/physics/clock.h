// 1 step ごとの時間を集め、Blood 版と同じ形の JSON を 1 行出す。
#include <stdio.h>
#include <stdlib.h>
#include <time.h>

static double now_ns(void)
{
	struct timespec t;
	clock_gettime(CLOCK_MONOTONIC, &t);
	return t.tv_sec * 1e9 + t.tv_nsec;
}

static int by_time(const void* a, const void* b)
{
	double x = *(const double*)a, y = *(const double*)b;
	return x < y ? -1 : x > y;
}

static void report(const char* name, double* ns, int steps, double last_y)
{
	double sum = 0;
	for (int i = 0; i < steps; i++) sum += ns[i];
	qsort(ns, steps, sizeof *ns, by_time);
	printf("{\"name\":\"%s\",\"steps\":%d,\"mean_ns\":%.0f,\"median_ns\":%.0f,\"p95_ns\":%.0f,\"last_y\":%.4f}\n", name, steps,
		   sum / steps, ns[steps / 2], ns[steps * 95 / 100], last_y);
}
