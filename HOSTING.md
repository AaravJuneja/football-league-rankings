# Free stack and hosting research

Public documentation checked **14 December 2026**. The project's hosting constraint is **no billing**: a free path that can be used without adding a payment method or activating a paid plan, and quotas that restrict use rather than charge. This is a capability comparison. The [direction for the first release](#direction-for-the-first-release) was added on 22 December. Nothing has been deployed.

## Direction for the first release

Use **Cloudflare Workers with static files only**, on the Free plan and a `workers.dev` address.

- **Why it fits:** models are fitted offline and each release is a set of finished files. Requests for static files are free and unlimited, so there is no database, scheduled job, or per-visit computation to exhaust.
- **Leave out:** R2, paid features, analytics, cookies, and third-party scripts or fonts.
- **While experimental:** ask search engines not to index the site, and set a strict content security policy.
- **Updates:** publish after a local refit and its checks. A failed refit leaves the previous release online with its date. Automate only after several manual releases have worked.
- **Before the first deployment:** recheck the current limits, confirm that no payment method is attached, and have the owner choose a corrections contact.

GitHub Pages is the fallback. On the Free plan it needs a public repository.

## Cloudflare Free

[Cloudflare Workers](https://www.cloudflare.com/products/workers/) advertises a no-credit-card start. The figures below are published Free limits rather than measured account headroom. Several limits apply account-wide and may be shared with other projects.

| Option | Free capabilities | Relevant constraints |
| --- | --- | --- |
| **Workers** | HTTP requests and programmable outbound fetch. [Platform limits](https://developers.cloudflare.com/workers/platform/limits/) list 100,000 requests/day, 10 ms CPU per invocation, 50 external subrequests, and 128 MB per isolate. | Six simultaneous outbound connections waiting for headers. Network wait and CPU are metered differently. Large payload parsing or statistical fitting can hit CPU or memory even when a request is quick on average. |
| **Static assets and Pages** | [Static assets served without invoking script](https://developers.cloudflare.com/workers/static-assets/billing-and-limitations/) have free, unlimited requests. [Pages](https://developers.cloudflare.com/pages/platform/limits/) supports 500 builds/month, 20,000 files per site, and 25 MiB per individual asset. | Data refresh and application build are distinct. Hourly Git builds throughout a 30-day month would require 720 builds, above the Pages Free limit. |
| **Cron Triggers** | [UTC scheduling](https://developers.cloudflare.com/workers/configuration/cron-triggers/) with five triggers per Free account and a 15-minute per-invocation wall time. | The Free 10 ms CPU and external-subrequest limits still apply. Availability of a trigger does not imply upstream freshness or execution of a large refit. |
| **D1** | [Limits](https://developers.cloudflare.com/d1/platform/limits/): 500 MB per database, 5 GB storage and ten databases per account. [Free quota](https://developers.cloudflare.com/d1/platform/pricing/): 5 million rows read and 100,000 rows written per day. | Rows scanned or changed matter independently of request count. Free invocation limits also constrain query count. Check actual row usage, available account capacity, and retention requirements separately. |
| **Workers KV** | [Free quota](https://developers.cloudflare.com/kv/platform/pricing/): 100,000 key reads and 1,000 writes/day. | [Consistency and propagation](https://developers.cloudflare.com/kv/concepts/how-kv-works/) can affect how quickly corrected results appear. One write per second per key also applies. |
| **Durable Objects and Workflows** | [SQLite-backed Durable Objects](https://developers.cloudflare.com/durable-objects/platform/limits/) have their [own Free quotas](https://developers.cloudflare.com/durable-objects/platform/pricing/). [Workflows Free](https://developers.cloudflare.com/workflows/reference/pricing/) includes 3,000 steps/day. | [Workflows limits](https://developers.cloudflare.com/workflows/reference/limits/) include 10 ms CPU per step and three days of state/log retention. Retries improve recovery, not upstream data quality or independent quota headroom. |

Static pages and small, bounded update tasks are plausible. Frequent global recomputes and historical backfills are unmeasured workloads. Existing public sports API limits are independent of all of the above. A vendor that requires IP allowlisting also needs a demonstrated no-billing compatibility path; no fixed outbound address was assumed.

## Other free hosting, storage, and scheduling

Hosts are listed for comparison, not as a proposed stack. For conditional entries, confirm the actual signup path without adding payment details before relying on them.

| Capability | Option and evidence | Constraint |
| --- | --- | --- |
| Static public site and docs | [GitHub Pages](https://docs.github.com/en/pages/getting-started-with-github-pages/github-pages-limits) from a public repo. Provider subdomain. | Static; 1 GB site limit and 100 GB/month soft bandwidth limit. GitHub Pages restricts hosting an online business or commercial SaaS. A public code repository need not use Pages. |
| Static site and short functions | [Netlify Free](https://www.netlify.com/pricing/) has a hard 300 credits/month without auto-recharge. [Scheduled Functions](https://docs.netlify.com/build/functions/scheduled-functions/) have a 30-second limit. | [A production deploy uses 15 credits](https://docs.netlify.com/manage/billing/billing-for-credit-based-plans/how-credits-work/), so 20 deploys alone use the full monthly allowance. Traffic and compute also count; account projects pause when exhausted. |
| Personal or noncommercial site/API | [Vercel Hobby](https://vercel.com/docs/plans/hobby) has fixed allowances; [terms](https://vercel.com/legal/terms) restrict it to personal or noncommercial use. | [Hobby Cron Jobs](https://vercel.com/docs/schedules/cron-jobs/usage-and-pricing) are daily per job with per-hour precision. Confirm onboarding before treating it as a no-card option. |
| Web process in Node or Python | [Render Free](https://render.com/docs/free) offers 750 instance hours per workspace/month; [Node hosting](https://render.com/hosting/nodejs) documents no card. | Sleeps after 15 idle minutes; local files are ephemeral; free Postgres expires in 30 days. An independent cron service is not in Free. Without a payment method, quota exhaustion suspends services or builds. |
| Repository CI and publication tasks | [GitHub Actions standard hosted runners](https://docs.github.com/en/billing/concepts/product-billing/github-actions) are free in public repos. | [Schedules](https://docs.github.com/en/actions/reference/workflows-and-actions/events-that-trigger-workflows#schedule) have a five-minute minimum, can be delayed or dropped, and are disabled in public repos after 60 days without activity. The [terms](https://docs.github.com/en/site-policy/github-terms/github-terms-for-additional-products-and-features) tie work to producing, testing, deploying, or publishing the repository's project. |
| Managed Postgres | [Neon](https://neon.com/pricing) explicitly requires no card. [Free limits](https://neon.com/docs/introduction/plans) list 1 GB per project, up to 20 GB per account, 100 compute-unit hours/project/month, and 5 GB public egress/project/month. [Supabase Free](https://supabase.com/pricing) has two active projects and 500 MB per database. | Neon scales to zero when idle and can suspend over-quota compute. Supabase [pauses inactive projects](https://supabase.com/docs/guides/platform/free-project-pausing), lacks automatic backups on Free, and needs an onboarding check for the intended account. |
| Managed SQLite or cache | [Turso](https://turso.tech/pricing) requires no credit card and lists 5 GB storage, 500 million reads and 10 million writes in rows/month. [Upstash Redis Free](https://upstash.com/pricing/redis) lists 500,000 commands and 10 GB bandwidth/month. | Separate quotas and retention semantics. Upstash says entering a card upgrades the database to pay-as-you-go, outside the constraint. Neither service guarantees scheduler or archive behavior. |
| External HTTP scheduling | [cron-job.org](https://cron-job.org/en/faq/) and [Upstash QStash Free](https://upstash.com/pricing/qstash), which lists 1,000 messages/day and ten active schedules. | Triggers an existing service. Does not provide application compute or repair data failures. cron-job.org documents a 30-second timeout. |

[Deno Deploy](https://docs.deno.com/deploy/changelog/) documents restricted Free limits until card verification; its full free headline allowance is not a confirmed no-card option. [Koyeb's signup policy](https://www.koyeb.com/blog/koyeb-is-joining-mistral-ai-to-build-the-future-of-ai-infrastructure) requires a payment method and a paid plan for new users. [Firebase Spark](https://firebase.google.com/docs/projects/billing/firebase-pricing-plans) has free static hosting and some database uses, but Cloud Functions require enabling billing. A trial credit, a temporary database, and a permanent no-billing service have different availability and recovery properties.

## Free software stack options

| Work | Software candidates | Consideration |
| --- | --- | --- |
| Inspect releases and historical files locally | [DuckDB](https://duckdb.org/docs/stable/) for Parquet and analytical queries; [SQLite](https://www.sqlite.org/copyright.html) for portable storage; [PostgreSQL](https://www.postgresql.org/about/licence/) if server-backed relational features matter. | Local libraries incur no hosting bill. Disk, runtime, backups, and operator availability still matter. Local SQLite and a hosted SQLite-based service have different limits. |
| Statistical research and evaluation | Python with [SciPy](https://scipy.org/) or [PyMC](https://www.pymc.io/), or [R](https://www.r-project.org/) with football research packages such as [footBayes](https://github.com/leoegidi/footBayes). | Benchmark actual run time, memory, portability, and reproducibility once candidate evidence and models are defined. A local fitting workload is not automatically portable to a free edge runtime. |
| Public documentation and interactive tables | Markdown on GitHub; [TypeScript](https://www.typescriptlang.org/) and a static-capable tool such as [Astro](https://docs.astro.build/en/basics/rendering-modes/) or [Vite](https://vite.dev/guide/static-deploy). | Static publication avoids per-reader compute where interaction can work over published data. Actual UX requirements and what the source licence permits determine what can ship publicly. |
| Scheduled fetching and publication | Host-native scheduler, repository publication job, or local operating-system scheduler with existing hardware. | Treat missed runs, correction pickup, and the scope of credentials as part of the comparison. JavaScript runtimes differ in Node APIs, outbound networking, file I/O, and package support. |

The pending sizing exercise in [PLAN.md](PLAN.md#4-confirm-no-billing-capacity) compares four workloads independently: static reads, recurring final-result checks, backfills, and repeated statistical fitting. Free plan suitability depends on which of those must run, which can wait, and how stale the public result can become when a quota is reached.
