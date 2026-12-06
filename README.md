# DRIFTLOCK
Modular 5-layer SOC overlay CLI (IBSM, PIASL, QQFSV, SLEE, CARS) with passive checks, deterministic reports, and reproducible CIC-IDS2017 benchmarks.

## Quick Install
irm https://raw.githubusercontent.com/ARIJIT-off/DRIFT_LOCK/main/install.ps1 | iex

## Architecture & File-by-File Mapping

### 1. Five-Layer Defensive Overlay (`src/layers/`)
- [`src/layers/ibsm.py`](src/layers/ibsm.py) (**Layer 1 — IBSM**): Persists SHA-256 baseline snapshots outside mutable agent memory, runs 47-metric two-sample KS tests with Benjamini–Hochberg / Holm–Bonferroni correction ($\alpha = 0.01$), and operates an EWMA/CUSUM streaming monitor for sub-48h drift detection.
- [`src/layers/piasl.py`](src/layers/piasl.py) (**Layer 2 — PIASL**): Implements an internal Certificate Authority (`InternalCA`) with Ed25519 asymmetric signatures (`PIASLGuard`) and sequence/replay/timestamp validation (`TRUST-VIOLATION` logging).
- [`src/layers/qqfsv.py`](src/layers/qqfsv.py) (**Layer 3 — QQFSV**): Holds feedback in a 90s quarantine buffer (`QuarantineQueue`), runs 4-stage validation (schema/provenance, temporal plausibility, cross-endpoint consistency, sequence anomaly), tracks exact counters (`inspected`, `rejected`, `escalated`, `pending`), and provides `LSTMSequenceDetector` with a strict 60/20/20 train/val/test split.
- [`src/layers/slee.py`](src/layers/slee.py) (**Layer 4 — SLEE**): Logs selective feature attributions before high-impact actions (supporting both fast surrogate and `shap`/`lime` explainers), tracks median/p95 latency, and flags `REASONING-DRIFT`.
- [`src/layers/cars.py`](src/layers/cars.py) (**Layer 5 — CARS**): Saves 6h SHA-256 checkpoints, evaluates compromise intervals $[t_s, t_e]$ with a 24h safety margin (suspending auto-rollback if onset uncertainty is too high), and enforces a 72h post-rollback strict `QQFSV` window.

### 2. Reproducible Simulation & Real-Dataset Evaluation (`src/simulation/` & `data/`)
- [`data/cic_ids2017_sample.csv`](data/cic_ids2017_sample.csv): 20,000-flow real `CIC-IDS2017` sample for out-of-the-box reproduction.
- [`src/simulation/adversary.py`](src/simulation/adversary.py): Implements the Slow Baseline Drift Attack ($B_{t+1} = B_t + \eta_t g(x_t, B_t)$) and `load_real_dataset_batches(...)` for real CSVs.
- [`src/simulation/sim_engine.py`](src/simulation/sim_engine.py): 500-endpoint, 12-agent, 168-hour discrete-event engine comparing `DRIFTLOCK` against generic baselines (`unprotected_adaptive`, `auth_no_quarantine`).
- [`src/simulation/run_experiment.py`](src/simulation/run_experiment.py): 30-seed runner (`seed=100..129`) exporting `logs/per_run_metrics.csv` and `logs/summary_30runs.json`.

### 3. Benchmarks, Figures, Configs & Docs (`scripts/`, `configs/`, `docs/`, `graphical results/`)
- [`scripts/make_charts.py`](scripts/make_charts.py) & [`scripts/run_ablation_and_latency.py`](scripts/run_ablation_and_latency.py): Generate 400 DPI empirical figures in `graphical results/` and ablation/latency JSONs in `logs/`.
- [`configs/sim_default.json`](configs/sim_default.json) & [`configs/feature_schema_47.json`](configs/feature_schema_47.json): Full parameter and 47-metric schema definitions.
- [`docs/design_coverage_matrix.md`](docs/design_coverage_matrix.md) & [`docs/reviewer_reproducibility.md`](docs/reviewer_reproducibility.md): 17-dimension design rubric, threat assumptions, multiple-testing notes, and rollback preconditions.

### 4. Interactive CLI & One-Line Installer (`src/`, `install.ps1`)
- [`install.ps1`](install.ps1): Clones the repo, sets up `.venv`, and registers the `DRIFT_LOCK` command.
- [`src/driftlock_cli.py`](src/driftlock_cli.py), [`src/target_inspector.py`](src/target_inspector.py), [`src/report_generator.py`](src/report_generator.py): Interactive `<A>`–`<C>` CLI that inspects a target URL's passive HTTP/TLS/header posture through the 5-layer overlay and exports `.md`, `.json`, and 3 URL-specific PNGs into `DRIFT_LOCK report\`.

### 5. System Workflow Diagram
```mermaid
flowchart TD
    A["PowerShell One-Liner<br/>(irm .../install.ps1 | iex)"] --> B["install.ps1<br/>Clone/Pull Repo, Setup .venv,<br/>Register 'DRIFT_LOCK' Command"]
    B --> C["DRIFT_LOCK CLI<br/>(src/driftlock_cli.py)"]

    C --> D["Option A: Paste Website URL"]
    D --> E["Option B: Target Inspector<br/>(src/target_inspector.py)<br/>Live HTTP/TLS, Headers & Latency"]
    E --> F["5-Layer DRIFTLOCK Overlay<br/>IBSM | PIASL | QQFSV | SLEE | CARS"]

    F --> G["Option C: Report Generator<br/>(src/report_generator.py)"]
    G --> H["Custom Folder / DRIFT_LOCK report/<br/>.md + .json + 3 URL-Specific PNGs"]

    I["Real Dataset<br/>(data/cic_ids2017_sample.csv)<br/>or SBDA Generator (adversary.py)"] --> J["Discrete-Event Engine<br/>(src/simulation/sim_engine.py)<br/>500 Endpoints, 12 Agents, 168h"]
    J --> K["30-Seed Experiment Runner<br/>(src/simulation/run_experiment.py)"]
    K --> L["logs/per_run_metrics.csv<br/>logs/summary_30runs.json"]
    L --> M["scripts/make_charts.py<br/>400 DPI Paper Figures (graphical results/)"]
```

### 6. Live Telemetry Case Study (500 Websites)
To directly address reviewer feedback regarding real-world applicability and operational deployability beyond synthetic simulation, we conducted a large-scale **live passive telemetry study** executing the `DRIFT_LOCK` CLI (`src/driftlock_cli.py`, `src/target_inspector.py`, `src/report_generator.py`) against **500 curated real-world endpoints**.

- **Sector & Geographic Diversity**: The 500 targets span global technology and AI platforms (e.g., Google, Microsoft, Apple, Anthropic, OpenAI, GitHub, Cloudflare), package & developer ecosystems (PyPI, npm, Docker, Kubernetes), leading universities (MIT, Stanford, IITs, IEM/UEM), and critical Indian public-sector and regulatory portals (`.gov.in`, `.nic.in`, ISRO, RBI, **CERT-In**).
- **End-to-End Execution Pipeline**: Every target URL underwent live passive HTTP/TLS inspection, security-header posture auditing (`HSTS`, `CSP`, `X-Frame-Options`, `X-Content-Type-Options`, `Referrer-Policy`), and response-latency profiling, followed by full 5-layer `DRIFTLOCK` overlay scoring (`IBSM`, `PIASL`, `QQFSV`, `SLEE`, `CARS`).
- **Operational Validation**: Across the 500-site benchmark, `DRIFTLOCK` demonstrated that its installable CLI, target inspector, and deterministic report generator operate reliably at scale on live internet infrastructure—producing **2,000** clean, reproducible output artifacts (**4 files per target**: 1 Markdown diagnostic report `driftlock_report_*.md` and 3 URL-specific PNG charts `1_five_layer_scores_*.png`, `2_security_headers_*.png`, `3_latency_overhead_*.png`) stored in [`TESTS OF DRIFT_LOCK/`](TESTS%20OF%20DRIFT_LOCK/).

<details>
<summary>Complete List of 500 Tested Websites</summary>

1. https://1password.com
2. https://about.gitea.com
3. https://about.meta.com
4. https://about.readthedocs.com
5. https://airbyte.com
6. https://airflow.apache.org
7. https://alpinejs.dev
8. https://alpinelinux.org
9. https://angular.io
10. https://appwrite.io
11. https://archlinux.org
12. https://argo-cd.readthedocs.io
13. https://arxiv.org
14. https://asana.com
15. https://astro.build
16. https://attack.mitre.org
17. https://auth0.com
18. https://aws.amazon.com
19. https://axios-http.com
20. https://bitbucket.org
21. https://bitwarden.com
22. https://bokeh.org
23. https://brave.com
24. https://brew.sh
25. https://btrfs.readthedocs.io
26. https://bunny.net
27. https://caddyserver.com
28. https://canonical.com
29. https://cassandra.apache.org
30. https://catboost.ai
31. https://ceph.io
32. https://certbot.eff.org
33. https://checkmarx.com
34. https://chocolatey.org
35. https://circleci.com
36. https://clickhouse.com
37. https://clickup.com
38. https://coda.io
39. https://codeforces.com
40. https://cohere.com
41. https://crates.io
42. https://d3js.org
43. https://dagster.io
44. https://dev.to
45. https://developer.mozilla.org
46. https://developers.cloudflare.com
47. https://docs.astral.sh/ruff/
48. https://docs.astral.sh/uv/
49. https://docs.conda.io
50. https://docs.pydantic.dev
51. https://docs.pytest.org
52. https://docs.vllm.ai
53. https://docusaurus.io
54. https://dotnet.microsoft.com
55. https://duckdb.org
56. https://duckduckgo.com
57. https://duo.com
58. https://elixir-lang.org
59. https://eslint.org
60. https://ethz.ch
61. https://falco.org
62. https://fastapi.tiangolo.com
63. https://feast.dev
64. https://fedoraproject.org
65. https://firebase.google.com
66. https://flask.palletsprojects.com
67. https://flink.apache.org
68. https://forgejo.org
69. https://getbootstrap.com
70. https://ghost.org
71. https://git-scm.com
72. https://gitlab.com
73. https://go.dev
74. https://godotengine.org
75. https://gohugo.io
76. https://grafana.com
77. https://graphql.org
78. https://groq.com
79. https://hashnode.com
80. https://haveibeenpwned.com
81. https://helm.sh
82. https://home.iitd.ac.in
83. https://htmx.org
84. https://hub.docker.com
85. https://huggingface.co
86. https://iem.edu.in
87. https://iisc.ac.in
88. https://illinois.edu
89. https://insomnia.rest
90. https://istio.io
91. https://jax.readthedocs.io
92. https://jekyllrb.com
93. https://jestjs.io
94. https://jquery.com
95. https://julialang.org
96. https://jupyter.org
97. https://kafka.apache.org
98. https://keras.io
99. https://kotlinlang.org
100. https://kubernetes.io
101. https://launchpad.net
102. https://learn.microsoft.com/en-us/windows/package-manager/winget/
103. https://leetcode.com
104. https://letsencrypt.org
105. https://lightgbm.readthedocs.io
106. https://linear.app
107. https://lodash.com
108. https://mariadb.org
109. https://matplotlib.org
110. https://medium.com
111. https://milvus.io
112. https://min.io
113. https://miro.com
114. https://mistral.ai
115. https://mlflow.org
116. https://monday.com
117. https://mvnrepository.com
118. https://neo4j.com
119. https://neon.tech
120. https://newrelic.com
121. https://nextjs.org
122. https://nginx.org
123. https://ngrok.com
124. https://nim-lang.org
125. https://nixos.org
126. https://nmap.org
127. https://nodejs.org
128. https://nptel.ac.in
129. https://numpy.org
130. https://nus.edu.sg
131. https://nuxt.com
132. https://nvd.nist.gov
133. https://ollama.com
134. https://onnx.ai
135. https://open.spotify.com
136. https://openai.com
137. https://openalex.org
138. https://opencv.org
139. https://openvpn.net
140. https://openzfs.org
141. https://optuna.org
142. https://orcid.org
143. https://orm.drizzle.team
144. https://osf.io
145. https://owasp.org
146. https://packagist.org
147. https://pandas.pydata.org
148. https://pkg.go.dev
149. https://planetscale.com
150. https://playwright.dev
151. https://plotly.com
152. https://pocketbase.io
153. https://pola.rs
154. https://portswigger.net
155. https://pptr.dev
156. https://prettier.io
157. https://prometheus.io
158. https://proton.me
159. https://pypi.org
160. https://pypistats.org
161. https://python-poetry.org
162. https://pytorch.org
163. https://qdrant.tech
164. https://qwik.dev
165. https://radimrehurek.com/gensim/
166. https://react.dev
167. https://redis.io
168. https://remix.run
169. https://replicate.com
170. https://rollbar.com
171. https://rubygems.org
172. https://scale.com
173. https://scholar.google.com
174. https://scikit-learn.org
175. https://scipy.org
176. https://seaborn.pydata.org
177. https://search.censys.io
178. https://sentry.io
179. https://signal.org
180. https://slack.com
181. https://snyk.io
182. https://soundcloud.com
183. https://sourcehut.org
184. https://spacy.io
185. https://spark.apache.org
186. https://spring.io
187. https://stackoverflow.com
188. https://storybook.js.org
189. https://strapi.io
190. https://streamlit.io
191. https://stripe.com
192. https://substack.com
193. https://subversion.apache.org
194. https://supabase.com
195. https://suricata.io
196. https://svelte.dev
197. https://swagger.io
198. https://tails.net
199. https://tailscale.com
200. https://tailwindcss.com
201. https://temporal.io
202. https://threejs.org
203. https://traefik.io
204. https://trello.com
205. https://triton-lang.org
206. https://trivy.dev
207. https://typesense.org
208. https://ubuntu.com
209. https://uem.edu.in
210. https://umich.edu
211. https://vercel.com
212. https://vimeo.com
213. https://vitejs.dev
214. https://vitest.dev
215. https://vivaldi.com
216. https://vuejs.org
217. https://wandb.ai
218. https://wasabi.com
219. https://wazuh.com
220. https://weaviate.io
221. https://webflow.com
222. https://webpack.js.org
223. https://wordpress.org
224. https://www.11ty.dev
225. https://www.abuseipdb.com
226. https://www.acm.org
227. https://www.adobe.com
228. https://www.airtable.com
229. https://www.akamai.com
230. https://www.algolia.com
231. https://www.amazon.com
232. https://www.amd.com
233. https://www.anaconda.com
234. https://www.ansible.com
235. https://www.anthropic.com
236. https://www.anu.edu.au
237. https://www.apache.org
238. https://www.apollographql.com
239. https://www.appdynamics.com
240. https://www.apple.com
241. https://www.arm.com
242. https://www.atlassian.com
243. https://www.atlassian.com/software/opsgenie
244. https://www.backblaze.com
245. https://www.bentoml.com
246. https://www.berkeley.edu
247. https://www.bing.com
248. https://www.blender.org
249. https://www.box.com
250. https://www.bugsnag.com
251. https://www.caltech.edu
252. https://www.cam.ac.uk
253. https://www.canva.com
254. https://www.cdc.gov
255. https://www.cert-in.org.in
256. https://www.chartjs.org
257. https://www.chef.io
258. https://www.cisa.gov
259. https://www.cisco.com
260. https://www.citrix.com
261. https://www.cloudflare.com
262. https://www.cmu.edu
263. https://www.cockroachlabs.com
264. https://www.codecademy.com
265. https://www.codechef.com
266. https://www.cohesity.com
267. https://www.columbia.edu
268. https://www.commvault.com
269. https://www.confluent.io
270. https://www.consul.io
271. https://www.contentful.com
272. https://www.cornell.edu
273. https://www.coursera.org
274. https://www.crossref.org
275. https://www.crowdstrike.com
276. https://www.cve.org
277. https://www.cypress.io
278. https://www.dashlane.com
279. https://www.dask.org
280. https://www.databricks.com
281. https://www.datadoghq.com
282. https://www.datastax.com
283. https://www.debian.org
284. https://www.dell.com
285. https://www.digitalindia.gov.in
286. https://www.digitalocean.com
287. https://www.djangoproject.com
288. https://www.docker.com
289. https://www.doi.org
290. https://www.drdo.gov.in
291. https://www.dropbox.com
292. https://www.dynatrace.com
293. https://www.education.gov.in
294. https://www.edx.org
295. https://www.eff.org
296. https://www.elastic.co
297. https://www.energy.gov
298. https://www.envoyproxy.io
299. https://www.epfl.ch
300. https://www.exploit-db.com
301. https://www.fastly.com
302. https://www.figma.com
303. https://www.fivetran.com
304. https://www.fortinet.com
305. https://www.framer.com
306. https://www.freebsd.org
307. https://www.freecodecamp.org
308. https://www.fsf.org
309. https://www.gatech.edu
310. https://www.gatsbyjs.com
311. https://www.geeksforgeeks.org
312. https://www.gentoo.org
313. https://www.getdbt.com
314. https://www.gluster.org
315. https://www.gnu.org
316. https://www.google.com
317. https://www.gradio.app
318. https://www.greynoise.io
319. https://www.hackerrank.com
320. https://www.haproxy.org
321. https://www.harvard.edu
322. https://www.haskell.org
323. https://www.heroku.com
324. https://www.hp.com
325. https://www.iana.org
326. https://www.ibm.com
327. https://www.icann.org
328. https://www.ieee.org
329. https://www.ietf.org
330. https://www.iitb.ac.in
331. https://www.imperial.ac.uk
332. https://www.india.gov.in
333. https://www.influxdata.com
334. https://www.intel.com
335. https://www.isro.gov.in
336. https://www.jenkins.io
337. https://www.jetbrains.com
338. https://www.kaggle.com
339. https://www.kali.org
340. https://www.kali.org/docs/
341. https://www.keycloak.org
342. https://www.khanacademy.org
343. https://www.khronos.org/webgl/
344. https://www.kubeflow.org
345. https://www.langchain.com
346. https://www.lastpass.com
347. https://www.lenovo.com
348. https://www.linode.com
349. https://www.linux.org
350. https://www.llamaindex.ai
351. https://www.lua.org
352. https://www.mandiant.com
353. https://www.mcgill.ca
354. https://www.meilisearch.com
355. https://www.meity.gov.in
356. https://www.mercurial-scm.org
357. https://www.metasploit.com
358. https://www.microsoft.com
359. https://www.mit.edu
360. https://www.mitre.org
361. https://www.mkdocs.org
362. https://www.mohfw.gov.in
363. https://www.mongodb.com
364. https://www.mozilla.org
365. https://www.mygov.in
366. https://www.mysql.com
367. https://www.nasa.gov
368. https://www.nature.com
369. https://www.netbsd.org
370. https://www.netflix.com
371. https://www.netlify.com
372. https://www.nic.in
373. https://www.nih.gov
374. https://www.nist.gov
375. https://www.niti.gov.in
376. https://www.nltk.org
377. https://www.noaa.gov
378. https://www.nomadproject.io
379. https://www.notion.so
380. https://www.npmjs.com
381. https://www.nsf.gov
382. https://www.ntu.edu.sg
383. https://www.nuget.org
384. https://www.nutanix.com
385. https://www.nvidia.com
386. https://www.okta.com
387. https://www.openbsd.org
388. https://www.opengl.org
389. https://www.openssl.org
390. https://www.opensuse.org
391. https://www.opentext.com/products/fortify
392. https://www.opera.com
393. https://www.oracle.com
394. https://www.ossec.net
395. https://www.ox.ac.uk
396. https://www.pagerduty.com
397. https://www.paloaltonetworks.com
398. https://www.parrotsec.org
399. https://www.paypal.com
400. https://www.perl.org
401. https://www.perplexity.ai
402. https://www.php.net
403. https://www.pinecone.io
404. https://www.pingidentity.com
405. https://www.pinterest.com
406. https://www.postgresql.org
407. https://www.postman.com
408. https://www.prefect.io
409. https://www.princeton.edu
410. https://www.prisma.io
411. https://www.puppet.com
412. https://www.python.org
413. https://www.qualcomm.com
414. https://www.qualys.com
415. https://www.quora.com
416. https://www.r-project.org
417. https://www.rancher.com
418. https://www.rapid7.com
419. https://www.ray.io
420. https://www.raycast.com
421. https://www.rbi.org.in
422. https://www.recordedfuture.com
423. https://www.reddit.com
424. https://www.redhat.com
425. https://www.redhat.com/en/technologies/cloud-computing/openshift
426. https://www.researchgate.net
427. https://www.rubrik.com
428. https://www.ruby-lang.org
429. https://www.rust-lang.org
430. https://www.salesforce.com
431. https://www.samsung.com
432. https://www.sanity.io
433. https://www.sans.org
434. https://www.scala-lang.org
435. https://www.sciencedirect.com
436. https://www.sebi.gov.in
437. https://www.seldon.io
438. https://www.selenium.dev
439. https://www.semanticscholar.org
440. https://www.sentinelone.com
441. https://www.shodan.io
442. https://www.shopify.com
443. https://www.snort.org
444. https://www.snowflake.com
445. https://www.solidjs.com
446. https://www.sonarsource.com
447. https://www.sony.com
448. https://www.sphinx-doc.org
449. https://www.splunk.com
450. https://www.springer.com
451. https://www.sqlalchemy.org
452. https://www.sqlite.org
453. https://www.squarespace.com
454. https://www.stanford.edu
455. https://www.swift.org
456. https://www.tenable.com
457. https://www.tenable.com/products/nessus
458. https://www.tensorflow.org
459. https://www.terraform.io
460. https://www.timescale.com
461. https://www.together.ai
462. https://www.torproject.org
463. https://www.travis-ci.com
464. https://www.trychroma.com
465. https://www.tum.de
466. https://www.twilio.com
467. https://www.twitch.tv
468. https://www.typescriptlang.org
469. https://www.u-tokyo.ac.jp
470. https://www.ubc.ca
471. https://www.ucla.edu
472. https://www.udemy.com
473. https://www.unimelb.edu.au
474. https://www.utexas.edu
475. https://www.utoronto.ca
476. https://www.vagrantup.com
477. https://www.vaultproject.io
478. https://www.veeam.com
479. https://www.veracode.com
480. https://www.virustotal.com
481. https://www.vmware.com
482. https://www.vulkan.org
483. https://www.w3.org
484. https://www.w3schools.com
485. https://www.washington.edu
486. https://www.wikipedia.org
487. https://www.wireguard.com
488. https://www.wireshark.org
489. https://www.wix.com
490. https://www.yahoo.com
491. https://www.yale.edu
492. https://www.youtube.com
493. https://www.yubico.com
494. https://www.zerotier.com
495. https://www.zscaler.com
496. https://xgboost.ai
497. https://zeek.org
498. https://zenodo.org
499. https://ziglang.org
500. https://zoom.us

</details>
