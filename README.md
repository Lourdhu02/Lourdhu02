<picture><source media="(max-width: 600px)" srcset="assets/hero-narrow.svg"><img src="assets/hero.svg" width="100%" alt="Lourdu Raju, senior AI engineer, Bengaluru. Vision models that are fast, honest and boring to run. 40M readings in production; 91% live accuracy, up from 79%; p50 latency 9× faster, 1,415 to 156 ms. An ink brush circle with a red seal."></picture>

<p>
  <a href="https://lourdhu02.github.io"><picture><source media="(prefers-color-scheme: dark)" srcset="assets/btn-portfolio-dark.svg"><img src="assets/btn-portfolio-light.svg" alt="Portfolio"></picture></a>&nbsp;&nbsp;
  <a href="https://www.linkedin.com/in/lourdhu"><picture><source media="(prefers-color-scheme: dark)" srcset="assets/btn-linkedin-dark.svg"><img src="assets/btn-linkedin-light.svg" alt="LinkedIn"></picture></a>&nbsp;&nbsp;
  <a href="mailto:b.lourdhuraju1234@gmail.com"><picture><source media="(prefers-color-scheme: dark)" srcset="assets/btn-email-dark.svg"><img src="assets/btn-email-light.svg" alt="Email"></picture></a>&nbsp;&nbsp;
  <a href="https://www.kaggle.com/blourdhuraju"><picture><source media="(prefers-color-scheme: dark)" srcset="assets/btn-kaggle-dark.svg"><img src="assets/btn-kaggle-light.svg" alt="Kaggle"></picture></a>
</p>

I build computer-vision systems that hold up in production: I train the models, compile them to TensorRT, serve them on Triton and ship them behind a canary. Outside work I build the tools I wanted to exist.

<br>

<picture><source media="(prefers-color-scheme: dark)" srcset="assets/h-work-dark.svg"><img src="assets/h-work-light.svg" alt="One. Selected work"></picture>

<picture><source media="(max-width: 600px)" srcset="assets/card-sujanix-narrow.svg"><img src="assets/card-sujanix.svg" width="100%" alt="Meter-reading OCR, in production at Sujanix. One photo in, one reading out, for a state electricity utility, up to 330K requests a day on one GPU. Live accuracy 91%, from 79%. Latency p50 156 ms, from 1,415 ms. Classifier compute 3.3 ms, from 309.5 ms. Throughput 321 images per second, from 19."></picture>

<details>
<summary>How these numbers were measured</summary>
<br>

- **79% → 91%:** live production traffic, over 40M readings.
- **Latency:** end to end from an office network, 3,965 test photos through each path. GPU path p50 156 ms, p95 205 ms; serverless p50 1,415 ms, p95 1,714 ms.
- **Classifier compute:** model time inside Triton, ONNX Runtime → TensorRT FP16.
- **Throughput:** single-image requests at 16 concurrent.
- **Capacity:** one NVIDIA L4 sustains 181 img/s at p95 340 ms with 0 errors, 12.6× the production peak.
- The work repos are private and belong to my employer. These figures come from their benchmark reports.

</details>

<a href="https://github.com/Lourdhu02/Lannotex"><picture><source media="(max-width: 600px)" srcset="assets/card-lannotex-narrow.svg"><img src="assets/card-lannotex.svg" width="100%" alt="Lannotex, open source, version 1.0. A desktop tool for labelling images that stays fast on real datasets. Offline, MIT, on PyPI. 0.2 ms per edit on a 200-shape image; 98 ms to reopen a 900 MP TIFF; more than 300 tests, with speed gated in CI."></picture></a>

<a href="https://github.com/lourdu-raju/svtrv3"><picture><source media="(max-width: 600px)" srcset="assets/card-svtrv3-narrow.svg"><img src="assets/card-svtrv3.svg" width="100%" alt="SVTRv3, research and development. A reader for seven-segment displays that predicts the lamps, then cross-checks them as characters. Nine views of each crop against glare; 3 to 55 million parameters in six sizes; 2 to 8 ms per image on a GPU."></picture></a>

[Lannotex](https://github.com/Lourdhu02/Lannotex) · [Lannotex docs](https://lourdhu02.github.io/Lannotex/) · [Lannotex on PyPI](https://pypi.org/project/lannotex/) · [SVTRv3](https://github.com/lourdu-raju/svtrv3)

<br>

<picture><source media="(prefers-color-scheme: dark)" srcset="assets/h-tools-dark.svg"><img src="assets/h-tools-light.svg" alt="Two. Tools"></picture>

<picture><source media="(max-width: 600px)" srcset="assets/tools-narrow.svg"><img src="assets/tools.svg" width="100%" alt="Tools I ship with. Models: PyTorch, ONNX, OpenCV, YOLO, Hugging Face. Serving: TensorRT, Triton, FastAPI, Docker, Kubernetes. Cloud and ops: AWS, DVC, MLflow, PostgreSQL, GitHub Actions. Code and agents: Python, C++, LangGraph, Qdrant, Linux."></picture>

<br>

<picture><source media="(prefers-color-scheme: dark)" srcset="assets/h-building-dark.svg"><img src="assets/h-building-light.svg" alt="Three. Also building"></picture>

- **[FinSentinelAI](https://github.com/Lourdhu02/fin-sentinal.ai):** questions over invoices, payslips and bank statements, answered by a local model with page-level sources.
- **[ECHOME](https://github.com/Lourdhu02/echome):** an agent with episodic, semantic and procedural memory, judged by ablation.
- **[Achilles](https://github.com/Lourdhu02/achilles):** the modern LLM stack rebuilt from scratch in 17 tested labs.
- **Courses and a paper:** [ML systems design](https://github.com/Lourdhu02/systems-design) · [machine learning from scratch](https://github.com/Lourdhu02/machine-learning-advanced) · [building on Claude](https://github.com/Lourdhu02/claude) · [No Final Save](https://philarchive.org/rec/BANNFS)

<br>

<picture><source media="(prefers-color-scheme: dark)" srcset="assets/h-notes-dark.svg"><img src="assets/h-notes-light.svg" alt="Four. Field notes"></picture>

- **Read the decoder before you blame the model.** A CTC decoder bug turned `4777.1` into `47.1` and cost 20 points of exact match. The fix was one line.
- **Profile before you buy hardware.** At full load the GPU sat at 45% while the CPU ran at 90%.
- **Never drop data silently.** Fire-and-forget archiving lost 475 objects in a burst. A disk spool now retries until every write lands.

<br>

<picture><source media="(max-width: 600px)" srcset="assets/closing-narrow.svg"><img src="assets/closing.svg" width="100%" alt="Think lightly of yourself and deeply of the world. Miyamoto Musashi, Dokkōdō, 1645. A red seal reading dō, the Way."></picture>
