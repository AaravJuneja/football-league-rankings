/* Compiled calculations for the registered sampler. model/native.py builds and calls this file.
   A v4 holds one value for each of the four chains, or for four posterior draws. */
#include <math.h>
#include <omp.h>
#include <string.h>

typedef double v4 __attribute__((vector_size(32)));
extern v4 _ZGVdN4v_exp(v4), _ZGVdN4v_log(v4);
#define EXP _ZGVdN4v_exp
#define LOG _ZGVdN4v_log
#define V(x) ((v4){(x), (x), (x), (x)})
#define LANES for (int c = 0; c < 4; c++)
#define MAX_THREADS 16
#define MAX_THRESHOLDS 64
#define MAX_GAP 32

typedef struct {
    int n, m, nt, threads;                       /* states, matches, draw thresholds, threads */
    const int *thr, *kind, *gap;                 /* threshold states; scale kind and season gap by state */
    const double *mean0, *fixed;
    const int *pptr, *pidx, *pkind, *pgap;       /* prior parents by state; a parent precedes its child */
    const double *pbase;
    const int *mptr, *midx, *mthr, *y;           /* matches, sorted by outcome */
    const double *mval;
    const double *center, *axes, *mean, *ml, *mq, *ls, *lsum;   /* transport map */
    const float *L;                              /* packed rows of its lower-triangular factor */
    double taper;
    v4 *w, *z, *s, *sb, *e, *zb, *acc;           /* work space; acc has n rows per thread */
} model;

/* Threads OpenMP actually supplies for a request. */
int team_size(int threads) {
    int size = 0;
#pragma omp parallel num_threads(threads)
#pragma omp single
    size = omp_get_num_threads();
    return size;
}

static int split_triangle(int n, int part, int parts) {
    return part == parts ? n : (int)(n * sqrt((double)part / parts));
}

static void lower_mul(const float *L, int from, int to, const v4 *restrict x, v4 *restrict out) {
    L += (size_t)from * (from + 1) / 2;
    for (int i = from; i < to; L += ++i) {
        v4 a = V(0), b = V(0), c = V(0), d = V(0);
        int j = 0;
        for (; j + 4 <= i + 1; j += 4) {
            a += V((double)L[j]) * x[j]; b += V((double)L[j + 1]) * x[j + 1];
            c += V((double)L[j + 2]) * x[j + 2]; d += V((double)L[j + 3]) * x[j + 3];
        }
        for (; j <= i; j++) a += V((double)L[j]) * x[j];
        out[i] = a + b + c + d;
    }
}

static void lower_tmul(const float *L, int from, int to, const v4 *restrict x, v4 *restrict out) {
    L += (size_t)from * (from + 1) / 2;
    int i = from;
    for (; i + 4 <= to; i += 4) {
        const float *r0 = L, *r1 = r0 + i + 1, *r2 = r1 + i + 2, *r3 = r2 + i + 3;
        v4 a = x[i], b = x[i + 1], c = x[i + 2], d = x[i + 3];
        for (int j = 0; j <= i; j++)
            out[j] += V((double)r0[j]) * a + V((double)r1[j]) * b + V((double)r2[j]) * c + V((double)r3[j]) * d;
        out[i + 1] += V((double)r1[i + 1]) * b + V((double)r2[i + 1]) * c + V((double)r3[i + 1]) * d;
        out[i + 2] += V((double)r2[i + 2]) * c + V((double)r3[i + 2]) * d;
        out[i + 3] += V((double)r3[i + 3]) * d;
        L = r3 + i + 4;
    }
    for (; i < to; L += ++i)
        for (int j = 0; j <= i; j++) out[j] += V((double)L[j]) * x[i];
}

/* Draw-threshold terms that every match in a group shares: log(1 - exp(-2t)) and its derivative. */
static void draw_terms(const model *k, const v4 *s, v4 *value, v4 *slope) {
    for (int t = 0; t < k->nt; t++) {
        LANES {
            double x = s[k->thr[t]][c], keep = -expm1(-2 * x);
            value[t][c] = log(keep); slope[t][c] = 2 * exp(-2 * x) / keep;
        }
    }
}

/* Log likelihood of matches [from, to). Adds its state gradient to sb when sb is given. */
static v4 likelihood(const model *k, const v4 *restrict s, int from, int to, const v4 *value, const v4 *slope,
                     v4 *restrict sb, int want_value) {
    const v4 one = V(1);
    v4 total = V(0), threshold_grad[MAX_THRESHOLDS] = {0};
    for (int i = from; i < to; i++) {
        int t = k->mthr[i];
        v4 g = V(0), th = s[k->thr[t]], dg, dt;
        for (int p = k->mptr[i]; p < k->mptr[i + 1]; p++) g += V(k->mval[p]) * s[k->midx[p]];
        if (k->y[i] == 1) {
            v4 x = one + EXP(g - th), x2 = one + EXP(-g - th), v = one / x, v2 = one / x2;
            dg = v - v2; dt = V(2.) - v - v2 + slope[t];
            if (want_value) total += value[t] - LOG(x) - LOG(x2);
        } else {
            v4 x = one + EXP(k->y[i] == 0 ? th - g : th + g), v = one / x;
            dg = k->y[i] == 0 ? one - v : v - one; dt = v - one;
            if (want_value) total -= LOG(x);
        }
        if (!sb) continue;
        threshold_grad[t] += dt;
        for (int p = k->mptr[i]; p < k->mptr[i + 1]; p++) sb[k->midx[p]] += V(k->mval[p]) * dg;
    }
    if (sb) for (int t = 0; t < k->nt; t++) sb[k->thr[t]] += threshold_grad[t];
    return total;
}

/* Negative log density in transport coordinates, up to a constant, and its gradient.
   Leaves the decoded states in k->s. value may be NULL; coordinates receives the five hyperparameters. */
static void potential_gradient(const model *k, const v4 *restrict u, v4 *restrict grad, double *value, v4 *coordinates) {
    static const double LOCATION[5] = {-0.69314718055994530942, 1.38629436111989061883, -2.30258509299404568402,
                                       -0.35667494393873237891, -1.20397280432593599262};
    static const double SCALE[5] = {.3, .6, .6, .4, .5};
    const int n = k->n;
    int team = 0;
    const double T = k->taper;
    const v4 one = V(1), zero = V(0);
    v4 h[5], q[5], tapered[5], tapered_slope[5], curved[5], curved_slope[5];
    for (int a = 0; a < 5; a++) {
        LANES {
            double r = u[a][c] / T, t = tanh(r), root = sqrt(1 + r * r);
            tapered[a][c] = T * t; tapered_slope[a][c] = 1 - t * t;
            curved[a][c] = 2 * T * T * (root - 1); curved_slope[a][c] = 2 * T * r / root;
        }
        h[a] = V(k->center[a]);
        for (int b = 0; b < 5; b++) h[a] += V(k->axes[5 * a + b]) * u[b];
        q[a] = V(LOCATION[a]) + V(SCALE[a]) * h[a];
        coordinates[a] = h[a];
    }
    /* By scale kind: fixed, tau, division, outside, UEFA, continuing, returning outside. */
    v4 tau = EXP(q[0]), rho = one / (one + EXP(-q[1])), sd = EXP(q[2]), outside = EXP(q[3]), kappa = EXP(q[4]);
    v4 power[2 * MAX_GAP], continuing, continuing_slope, returning[MAX_GAP], returning_slope[MAX_GAP];
    power[0] = one;
    for (int i = 1; i < 2 * MAX_GAP; i++) power[i] = power[i - 1] * rho;
    LANES {
        double r = sqrt(1 - rho[c] * rho[c]);
        continuing[c] = tau[c] * r; continuing_slope[c] = -tau[c] * rho[c] / r;
        for (int g = 1; g < MAX_GAP; g++) {
            double t = sqrt(1 - power[2 * g][c]);
            returning[g][c] = outside[c] * t; returning_slope[g][c] = -outside[c] * g * power[2 * g - 1][c] / t;
        }
    }
#define STATE_SCALE(i) (k->kind[i] == 0 ? V(k->fixed[i]) : k->kind[i] == 1 ? tau : k->kind[i] == 2 ? sd : k->kind[i] == 3 ? outside \
                        : k->kind[i] == 4 ? kappa : k->kind[i] == 5 ? continuing : returning[k->gap[i]])
#define PARENT_FACTOR(p) (k->pkind[p] == 0 ? one : k->pkind[p] == 1 ? power[k->pgap[p]] : one - power[k->pgap[p]])
    v4 *w = k->w, *z = k->z, *s = k->s, *sb = k->sb, *zb = k->zb, *scale = k->e;
    v4 draw_value[MAX_THRESHOLDS], draw_slope[MAX_THRESHOLDS], part[MAX_THREADS];
    v4 log_prior = zero, log_scale = zero, hyper[5] = {0}, linear[5] = {0}, quadratic[5] = {0}, scaling[5] = {0};
    for (int b = 0; b < 5; b++) log_scale += V(k->lsum[b]) * tapered[b];

#pragma omp parallel num_threads(k->threads)
    {
        const int me = omp_get_thread_num(), threads = omp_get_num_threads();
#pragma omp single
        team = threads;
        v4 *own = k->acc + (size_t)me * n;
        int from = split_triangle(n, me, threads), to = split_triangle(n, me + 1, threads);
        lower_mul(k->L, from, to, u + 5, w);
        for (int i = from; i < to; i++) {
            v4 a = zero, m = V(k->mean[i]);
            for (int b = 0; b < 5; b++) {
                a += V(k->ls[5 * i + b]) * tapered[b];
                m += V(k->ml[5 * i + b]) * u[b] + V(k->mq[5 * i + b]) * curved[b];
            }
            scale[i] = EXP(a); w[i] *= scale[i]; z[i] = m + w[i];
        }
#pragma omp barrier
#pragma omp single
        {
            for (int i = 0, t = 0; i < n; i++) {
                if (t < k->nt && k->thr[t] == i) { s[i] = EXP(z[i]); t++; continue; }
                v4 r = V(k->mean0[i]) + STATE_SCALE(i) * z[i];
                for (int p = k->pptr[i]; p < k->pptr[i + 1]; p++) r -= V(k->pbase[p]) * PARENT_FACTOR(p) * s[k->pidx[p]];
                s[i] = r;
            }
            draw_terms(k, s, draw_value, draw_slope);
        }
        memset(own, 0, n * sizeof(v4));
        part[me] = likelihood(k, s, (long)k->m * me / threads, (long)k->m * (me + 1) / threads, draw_value, draw_slope,
                              own, value != NULL);
#pragma omp barrier
#pragma omp single
        {
            for (int i = 0; i < n; i++) { sb[i] = k->acc[i]; for (int t = 1; t < threads; t++) sb[i] += k->acc[(size_t)t * n + i]; }
            v4 d_tau = zero, d_rho = zero, d_sd = zero, d_outside = zero, d_kappa = zero;
            for (int i = n - 1, t = k->nt - 1; i >= 0; i--) {
                v4 l = sb[i];
                if (t >= 0 && k->thr[t] == i) {
                    v4 d = (s[i] - V(.55)) / V(.15);
                    log_prior += z[i] - V(.5) * d * d;
                    zb[i] = l * s[i] + one - d * s[i] / V(.15);
                    t--;
                    continue;
                }
                v4 lz = l * z[i], sc = STATE_SCALE(i);
                switch (k->kind[i]) {
                    case 1: d_tau += lz * tau; break;
                    case 2: d_sd += lz * sd; break;
                    case 3: d_outside += lz * outside; break;
                    case 4: d_kappa += lz * kappa; break;
                    case 5: d_tau += lz * continuing; d_rho += lz * continuing_slope; break;
                    case 6: d_outside += lz * sc; d_rho += lz * returning_slope[k->gap[i]];
                }
                zb[i] = l * sc - z[i];
                log_prior -= V(.5) * z[i] * z[i];
                for (int p = k->pptr[i]; p < k->pptr[i + 1]; p++) {
                    int j = k->pidx[p], g = k->pgap[p];
                    sb[j] -= V(k->pbase[p]) * PARENT_FACTOR(p) * l;
                    if (k->pkind[p])
                        d_rho += V((k->pkind[p] == 1 ? -g : g) * k->pbase[p]) * power[g - 1] * s[j] * l;
                }
            }
            v4 raw[5] = {d_tau, d_rho * rho * (one - rho), d_sd, d_outside, d_kappa};
            for (int a = 0; a < 5; a++) { hyper[a] = V(SCALE[a]) * raw[a] - h[a]; log_prior -= V(.5) * h[a] * h[a]; }
            for (int i = 0; i < n; i++) {
                v4 r = zb[i], x = r * w[i];
                for (int b = 0; b < 5; b++) {
                    linear[b] += V(k->ml[5 * i + b]) * r; quadratic[b] += V(k->mq[5 * i + b]) * r;
                    scaling[b] += V(k->ls[5 * i + b]) * x;
                }
                zb[i] = -r * scale[i];
            }
        }
        memset(own, 0, to * sizeof(v4));
        lower_tmul(k->L, from, to, zb, own);
#pragma omp barrier
#pragma omp for schedule(static)
        for (int i = 0; i < n; i++) {
            v4 total = zero;
            for (int t = 0; t < threads; t++) if (i < split_triangle(n, t + 1, threads)) total += k->acc[(size_t)t * n + i];
            grad[5 + i] = total;
        }
    }
    for (int b = 0; b < 5; b++) {
        v4 r = linear[b] + quadratic[b] * curved_slope[b] + (scaling[b] + V(k->lsum[b])) * tapered_slope[b];
        for (int a = 0; a < 5; a++) r += V(k->axes[5 * a + b]) * hyper[a];
        grad[b] = -r;
    }
    if (value) {
        v4 total = log_prior + log_scale;
        for (int t = 0; t < team; t++) total += part[t];
        LANES value[c] = -total[c];
    }
}

/* Leapfrog steps with an identity mass matrix. With steps = 0, only evaluates the starting point. */
void trajectory(const model *k, v4 *restrict q, v4 *restrict p, v4 *restrict grad, double step, int steps,
                double *value, v4 *coordinates) {
    const int size = k->n + 5;
    if (!steps) { potential_gradient(k, q, grad, value, coordinates); return; }
    for (int i = 0; i < size; i++) p[i] -= V(.5 * step) * grad[i];
    for (int r = 1; r <= steps; r++) {
        for (int i = 0; i < size; i++) q[i] += V(step) * p[i];
        potential_gradient(k, q, grad, r == steps ? value : NULL, coordinates);
        double kick = r == steps ? .5 * step : step;
        for (int i = 0; i < size; i++) p[i] -= V(kick) * grad[i];
    }
}

/* Load up to four rows of a draws-by-columns matrix, repeating the last row to fill the lanes. */
static inline v4 load(const double *x, int columns, int row, int rows, int column) {
    v4 r;
    LANES r[c] = x[(size_t)(row + c < rows ? row + c : rows - 1) * columns + column];
    return r;
}

/* Total match log likelihood of each state row. */
void log_likelihoods(const model *k, const double *states, int draws, double *out) {
#pragma omp parallel for num_threads(k->threads) schedule(static)
    for (int d = 0; d < draws; d += 4) {
        v4 s[k->n], value[MAX_THRESHOLDS], slope[MAX_THRESHOLDS];
        for (int i = 0; i < k->n; i++) s[i] = load(states, k->n, d, draws, i);
        draw_terms(k, s, value, slope);
        v4 r = likelihood(k, s, 0, k->m, value, slope, NULL, 1);
        for (int c = 0; c < 4 && d + c < draws; c++) out[d + c] = r[c];
    }
}

/* Mean whole-roster points share of each league under the equal-league opponent pool.
   Points shares of a pair sum to one, so own-league pairs contribute exactly one half and
   each cross-league pair is needed once. */
void league_shares(const double *ratings, const double *home, const double *threshold, int draws, int clubs,
                   const int *ends, int leagues, int threads, double *out) {
#pragma omp parallel for num_threads(threads) schedule(static)
    for (int d = 0; d < draws; d += 4) {
        const v4 one = V(1);
        v4 up[clubs], down[clubs], total[leagues];
        v4 h = load(home, 1, d, draws, 0), t = load(threshold, 1, d, draws, 0);
        v4 win_home = EXP(t - h), win_away = EXP(t + h), lose_home = EXP(-t - h), lose_away = EXP(h - t);
        for (int i = 0; i < clubs; i++) { up[i] = EXP(load(ratings, clubs, d, draws, i)); down[i] = one / up[i]; }
        for (int a = 0; a < leagues; a++) total[a] = V(.5);
        for (int a = 0; a < leagues; a++) for (int b = a + 1; b < leagues; b++) {
            int a0 = a ? ends[a - 1] : 0, b0 = b ? ends[b - 1] : 0, pairs = (ends[a] - a0) * (ends[b] - b0);
            v4 sum = V(0);
            for (int i = a0; i < ends[a]; i++) for (int j = b0; j < ends[b]; j++) {
                v4 r = up[i] * down[j];
                /* P(win) + P(win or draw), at home and then away */
                sum += r / (r + win_home) + r / (r + lose_home) + r / (r + win_away) + r / (r + lose_away);
            }
            sum /= V(4. * pairs);
            total[a] += sum; total[b] += one - sum;
        }
        for (int a = 0; a < leagues; a++)
            for (int c = 0; c < 4 && d + c < draws; c++) out[(size_t)(d + c) * leagues + a] = total[a][c] / leagues;
    }
}

/* Log posterior of the states at fixed hyperparameters, its gradient, and optionally the lower triangle of
   the negative Hessian. scale and coefficient hold the prior's residual scales and parent coefficients. */
double conditional(const model *k, const double *scale, const double *coefficient, const double *s,
                   double *grad, double *hessian) {
    const int n = k->n;
    double total = 0, value[MAX_THRESHOLDS], slope[MAX_THRESHOLDS], weight[MAX_THRESHOLDS];
    memset(grad, 0, n * sizeof(double));
    if (hessian) memset(hessian, 0, (size_t)n * n * sizeof(double));
#define ADD(a, b, x) hessian[(size_t)((a) > (b) ? (a) : (b)) * n + ((a) > (b) ? (b) : (a))] += (x)
    for (int i = 0; i < n; i++) {
        double r = s[i] - k->mean0[i], precision = 1 / (scale[i] * scale[i]);
        for (int p = k->pptr[i]; p < k->pptr[i + 1]; p++) r += coefficient[p] * s[k->pidx[p]];
        total -= .5 * r * r * precision;
        grad[i] -= r * precision;
        if (hessian) ADD(i, i, precision);
        for (int p = k->pptr[i]; p < k->pptr[i + 1]; p++) {
            grad[k->pidx[p]] -= r * precision * coefficient[p];
            if (!hessian) continue;
            ADD(i, k->pidx[p], precision * coefficient[p]);
            for (int o = k->pptr[i]; o <= p; o++) ADD(k->pidx[p], k->pidx[o], precision * coefficient[p] * coefficient[o]);
        }
    }
    for (int t = 0; t < k->nt; t++) {
        double x = s[k->thr[t]], keep = -expm1(-2 * x);
        if (!(x > 0)) return -INFINITY;
        value[t] = log(keep); slope[t] = 2 * exp(-2 * x) / keep; weight[t] = 2 * slope[t] / keep;
    }
    for (int i = 0; i < k->m; i++) {
        int t = k->mthr[i], from = k->mptr[i], to = k->mptr[i + 1];
        double g = 0, th = s[k->thr[t]], dg, dt, gg, gt, tt;
        for (int p = from; p < to; p++) g += k->mval[p] * s[k->midx[p]];
        double x = exp(g - th), y = exp(-g - th), home = x / (1 + x), away = y / (1 + y), hw = home / (1 + x), aw = away / (1 + y);
        if (k->y[i] == 0) { total -= log1p(1 / x); dg = 1 - home; dt = home - 1; gg = tt = hw; gt = -hw; }
        else if (k->y[i] == 2) { total -= log1p(1 / y); dg = away - 1; dt = away - 1; gg = tt = gt = aw; }
        else {
            total += value[t] - log1p(x) - log1p(y);
            dg = away - home; dt = home + away + slope[t]; gg = hw + aw; gt = aw - hw; tt = hw + aw + weight[t];
        }
        grad[k->thr[t]] += dt;
        if (hessian) ADD(k->thr[t], k->thr[t], tt);
        for (int p = from; p < to; p++) {
            grad[k->midx[p]] += k->mval[p] * dg;
            if (!hessian) continue;
            ADD(k->midx[p], k->thr[t], k->mval[p] * gt);
            for (int o = from; o <= p; o++) ADD(k->midx[p], k->midx[o], k->mval[p] * k->mval[o] * gg);
        }
    }
    return total;
}
