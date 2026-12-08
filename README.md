<picture><source media="(max-width: 600px)" srcset="assets/hero-narrow.svg"><img src="assets/hero.svg" width="100%" alt="Lourdu Raju, senior AI engineer, Bengaluru. Vision models that are fast, honest and boring to run. 40M readings in production; 91% live accuracy, up from 79%; p50 latency 9× faster, 1,415 to 156 ms; 330K requests on the busiest day. An ink brush circle with a red seal."></picture>

<p>
  <a href="https://lourdhu02.github.io"><picture><source media="(prefers-color-scheme: dark)" srcset="assets/btn-portfolio-dark.svg"><img src="assets/btn-portfolio-light.svg" alt="Portfolio"></picture></a>&nbsp;&nbsp;
  <a href="https://www.linkedin.com/in/lourdhu"><picture><source media="(prefers-color-scheme: dark)" srcset="assets/btn-linkedin-dark.svg"><img src="assets/btn-linkedin-light.svg" alt="LinkedIn"></picture></a>&nbsp;&nbsp;
  <a href="mailto:b.lourdhuraju1234@gmail.com"><picture><source media="(prefers-color-scheme: dark)" srcset="assets/btn-email-dark.svg"><img src="assets/btn-email-light.svg" alt="Email"></picture></a>&nbsp;&nbsp;
  <a href="https://www.kaggle.com/blourdhuraju"><picture><source media="(prefers-color-scheme: dark)" srcset="assets/btn-kaggle-dark.svg"><img src="assets/btn-kaggle-light.svg" alt="Kaggle"></picture></a>
</p>

**Lourdu Raju** · Senior AI Engineer in Bengaluru, India. I build computer-vision and OCR systems that hold up in production: I train the models, compile them to TensorRT, serve them on NVIDIA Triton and ship them behind a canary. I also build LLM systems: retrieval-augmented generation (RAG), AI agents with long-term memory, and the evals that keep them honest.

<picture><source media="(prefers-color-scheme: dark)" srcset="assets/h-work-dark.svg"><img src="assets/h-work-light.svg" alt="One. Selected work"></picture>

<picture><source media="(max-width: 600px)" srcset="assets/card-sujanix-narrow.svg"><img src="assets/card-sujanix.svg" width="100%" alt="Meter-reading OCR, in production at Sujanix. One photo in, one reading out, for a state electricity utility. Live accuracy 91%, from 79%. Latency p50 156 ms, from 1,415 ms. Classifier compute 3.3 ms, from 309.5 ms. Throughput 321 images per second, from 19. Nine TensorRT FP16 engines on Triton, all on one NVIDIA L4. A canary router with a hash split; any error or 3 second timeout falls back to serverless. One L4 sustains 181 images per second at p95 340 ms, 12.6 times the production peak. An on-disk spool retries S3 and DynamoDB until every request is archived. Releases record git SHA, data version and config; ONNX parity checked to 1.2e-5. Container image 4.43 GB to 2.2 GB; SVTRv2 training 80 to 305 images per second."></picture>

<details>
<summary>How these numbers were measured</summary>
<br>

- **79% → 91%:** live production traffic, over 40M readings.
- **Latency:** end to end from an office network, 3,965 test photos through each path. GPU path p50 156 ms, p95 205 ms; serverless p50 1,415 ms, p95 1,714 ms.
- **Classifier compute:** model time inside Triton, ONNX Runtime → TensorRT FP16.
- **Throughput:** single-image requests at 16 concurrent.
- **Capacity:** a stepped load test of 67,719 requests on one g6.2xlarge (NVIDIA L4). The production peak (14.4 req/s) and the busiest day (330,707 requests) come from CloudWatch.
- **Test set:** 2,950 meter photos and 1,015 non-meter photos; exact match of the full reading.
- The work repos are private and belong to my employer. These figures come from their benchmark reports.

</details>

<a href="https://github.com/Lourdhu02/Lannotex"><picture><source media="(max-width: 600px)" srcset="assets/card-lannotex-narrow.svg"><img src="assets/card-lannotex.svg" width="100%" alt="Lannotex, open source, version 1.0. A desktop tool for labelling images that stays fast on real datasets. Offline, MIT, on PyPI. 0.2 ms per edit on a 200-shape image; 98 ms to reopen a 900 MP TIFF; 13.8 ms to save, from 4,986; more than 300 tests, with speed gated in CI. Boxes, polygons and classes, with every shortcut remappable. Exports YOLO, COCO, Pascal VOC, LabelMe and CSV, and imports them. A recovery draft within 250 ms; undo history survives a crash. One SQLite file per dataset; no account, no telemetry. Team review over LAN with per-reviewer tokens and an audit history. Headless export, import and analyze for CI."></picture></a>

<a href="https://github.com/lourdu-raju/svtrv3"><picture><source media="(max-width: 600px)" srcset="assets/card-svtrv3-narrow.svg"><img src="assets/card-svtrv3.svg" width="100%" alt="SVTRv3, research and development. A reader for seven-segment meter displays, from training to export in one package. Nine views of each crop against glare; 3 to 55 million parameters; 2 to 8 ms per image on a GPU; six sizes, nano to xlarge. A Lamp-CTC head reads a digit as seven lamps. A character head cross-checks every reading. Nine views per crop, fused by a learned gate. A calibration report gives the confidence needed for 90 to 99% accuracy. One CLI to check, train, validate, predict, benchmark and export. The architecture is frozen by a test, and runs resume exactly."></picture></a>

[Lannotex](https://github.com/Lourdhu02/Lannotex) · [Lannotex docs](https://lourdhu02.github.io/Lannotex/) · [Lannotex on PyPI](https://pypi.org/project/lannotex/) · [SVTRv3](https://github.com/lourdu-raju/svtrv3)

<picture><source media="(prefers-color-scheme: dark)" srcset="assets/h-notes-dark.svg"><img src="assets/h-notes-light.svg" alt="Two. Field notes"></picture>

<picture><source media="(max-width: 600px)" srcset="assets/notes-narrow.svg"><img src="assets/notes.svg" width="100%" alt="What production taught me. The decoder that ate digits: a release fell to 64.2% exact match because the CTC decoder kept its repeat check across blank frames, so 4777.1 came out as 47.1; one line brought it back to 84.0%. The cliff: throughput dropped as load rose because one classifier was still on ONNX Runtime; on TensorRT its compute went from 309.5 ms to 3.3 ms. The missing 475: fire-and-forget archiving lost 475 objects under burst load; a disk spool now retries until every write lands. The wrong suspect: at 181 images per second the GPU sat near 45% while the host CPU ran at 85 to 92%. The hardest photos: retraining on production crops gained 8.7 points on low-quality photos and took the test set from 87.7% to 90.1%. The gate: promotion waits on p50, p95 and p99 latency and a deterministic A/B run; exact match went 83.4% to 87.8% on 2,950 labelled photos."></picture>

<picture><source media="(prefers-color-scheme: dark)" srcset="assets/h-skills-dark.svg"><img src="assets/h-skills-light.svg" alt="Three. Skills"></picture>

<picture><source media="(max-width: 600px)" srcset="assets/skills-narrow.svg"><img src="assets/skills.svg" width="100%" alt="What I do: computer vision and OCR, GPU inference, MLOps and release, ML system design, LLM engineering, RAG and search, AI agents, data and training. Tools I ship with. Models: PyTorch, ONNX, OpenCV, YOLO, Hugging Face. Serving: TensorRT, Triton, FastAPI, NGINX, Docker. Cloud: AWS, Kubernetes, PostgreSQL, Redis, Linux. MLOps: DVC, MLflow, Weights and Biases, Git, GitHub Actions. LLMs: LangGraph, LangChain, Ollama, Qdrant, scikit-learn. Code: Python, C++, TypeScript, Bash, NumPy."></picture>

<sub>**Computer vision:** object detection, oriented bounding boxes, OCR, scene-text recognition, CTC, image classification · **Inference:** TensorRT, NVIDIA Triton, ONNX Runtime, quantization, model optimization, low-latency serving · **MLOps:** model deployment, canary releases, A/B testing, DVC, MLflow, CI/CD, monitoring, load testing · **LLMs:** large language models, fine-tuning, LoRA, RAG, hybrid search, reranking, vector databases, evals · **Agents:** LangGraph, tool use, MCP, agent memory · **Stack:** Python, PyTorch, C++, FastAPI, Docker, Kubernetes, AWS</sub>

<picture><source media="(prefers-color-scheme: dark)" srcset="assets/h-building-dark.svg"><img src="assets/h-building-light.svg" alt="Four. Also building"></picture>

<picture><source media="(max-width: 600px)" srcset="assets/building-narrow.svg"><img src="assets/building.svg" width="100%" alt="Open source, courses and writing. FinSentinelAI: local RAG over financial documents with BM25 and dense search, rank fusion and page-level sources. ECHOME: an agent with episodic, semantic and procedural memory, judged by a three-way ablation. Achilles: the modern LLM stack from scratch in 17 tested labs, autograd to FlashAttention in Triton. ML systems design: a 15-module course. Machine learning from scratch: theory first, built in NumPy up to Transformers. Building on Claude: a ten-module course on the API, tool use, agents, MCP and evals. No Final Save: a paper on identity and control in machines that never shut down. Spacedrift: the ML services studio I founded."></picture>

[FinSentinelAI](https://github.com/Lourdhu02/fin-sentinal.ai) · [ECHOME](https://github.com/Lourdhu02/echome) · [Achilles](https://github.com/Lourdhu02/achilles) · [ML systems design](https://github.com/Lourdhu02/systems-design) · [Machine learning from scratch](https://github.com/Lourdhu02/machine-learning-advanced) · [Building on Claude](https://github.com/Lourdhu02/claude) · [No Final Save](https://philarchive.org/rec/BANNFS) · [Spacedrift](https://spacedrift.in)

<picture><source media="(prefers-color-scheme: dark)" srcset="assets/h-path-dark.svg"><img src="assets/h-path-light.svg" alt="Five. Path"></picture>

<picture><source media="(max-width: 600px)" srcset="assets/path-narrow.svg"><img src="assets/path.svg" width="100%" alt="Career. 2026 to now: senior AI engineer at Sujanix, meter-reading OCR from models to TensorRT, Triton and production. 2024 to 2025: founder of Spacedrift, ML builds, data annotation and research support. 2024: data science intern at Brainovision, forecasting with GBM ensembles, +15% accuracy. Kaggle Notebooks Expert. Machine Learning Specialization, DeepLearning.AI and Stanford. Data Science with Python, NPTEL and IIT Madras."></picture>

<picture><source media="(prefers-color-scheme: dark)" srcset="assets/h-stats-dark.svg"><img src="assets/h-stats-light.svg" alt="Six. Stats"></picture>

<picture><source media="(max-width: 600px)" srcset="assets/stats-narrow.svg"><img src="assets/stats.svg" width="100%" alt="GitHub in numbers, refreshed daily: contributions, commits and pull requests over the last twelve months, public repositories, stars and followers; a contribution calendar; longest and current streaks, active days, daily average, busiest day and weekday; languages; and the most-starred repositories."></picture>

<picture><source media="(prefers-color-scheme: dark)" srcset="assets/h-rules-dark.svg"><img src="assets/h-rules-light.svg" alt="Seven. Rules"></picture>

<picture><source media="(max-width: 600px)" srcset="assets/rules-narrow.svg"><img src="assets/rules.svg" width="100%" alt="Seven rules. Measure before you claim. A model isn't done until it survives production. Read the decoder before you blame the model. Profile before you buy hardware. Never drop data silently. Ship behind a canary, and keep a fallback. Delete more than you add. Think lightly of yourself and deeply of the world: Miyamoto Musashi, Dokkōdō, 1645. A red seal reading dō, the Way."></picture>
