<picture><source media="(max-width: 600px)" srcset="assets/hero-narrow.svg"><img src="assets/hero.svg" width="100%" alt="Lourdu Raju, senior AI engineer, Bengaluru. Vision models that are fast, honest and boring to run. 40M readings in production; 91% live accuracy, up from 79%; p50 latency 9× faster, 1,415 to 156 ms. An ink brush circle with a red seal reading Raju."></picture>

<p>
  <a href="https://lourdhu02.github.io"><picture><source media="(prefers-color-scheme: dark)" srcset="assets/btn-portfolio-dark.svg"><img src="assets/btn-portfolio-light.svg" alt="Portfolio"></picture></a>&nbsp;&nbsp;
  <a href="https://www.linkedin.com/in/lourdhu"><picture><source media="(prefers-color-scheme: dark)" srcset="assets/btn-linkedin-dark.svg"><img src="assets/btn-linkedin-light.svg" alt="LinkedIn"></picture></a>&nbsp;&nbsp;
  <a href="mailto:b.lourdhuraju1234@gmail.com"><picture><source media="(prefers-color-scheme: dark)" srcset="assets/btn-email-dark.svg"><img src="assets/btn-email-light.svg" alt="Email"></picture></a>&nbsp;&nbsp;
  <a href="https://www.kaggle.com/blourdhuraju"><picture><source media="(prefers-color-scheme: dark)" srcset="assets/btn-kaggle-dark.svg"><img src="assets/btn-kaggle-light.svg" alt="Kaggle"></picture></a>
</p>

I build computer-vision systems that hold up in production. I train the models, compile them to TensorRT, serve them on Triton and ship them behind a canary. Outside work I build the tools I wanted to exist and rebuild papers until I understand them.

<br>

<picture><source media="(prefers-color-scheme: dark)" srcset="assets/h-work-dark.svg"><img src="assets/h-work-light.svg" alt="One. Selected work"></picture>

### Meter-reading OCR · Sujanix

I own the meter-reading platform for a state electricity utility. One photo goes in and one reading comes out, up to **330K requests a day**: nine TensorRT engines on Triton, on a single NVIDIA L4, with a serverless fallback.

<picture><source media="(max-width: 600px)" srcset="assets/ledger-narrow.svg"><img src="assets/ledger.svg" width="100%" alt="Production results. Live accuracy 91%, from 79%. Latency p50 156 ms, from 1,415 ms. Classifier compute 3.3 ms, from 309.5 ms. Throughput 321 images per second, from 19."></picture>

<details>
<summary>How these numbers were measured</summary>
<br>

- **79% → 91%:** live production traffic, over 40M readings.
- **Latency:** end to end from an office network, 3,965 test photos through each path. GPU path p50 156 ms, p95 205 ms; serverless p50 1,415 ms, p95 1,714 ms.
- **Classifier compute:** model time inside Triton, ONNX Runtime → TensorRT FP16.
- **Throughput:** single-image requests at 16 concurrent.
- **Capacity:** one L4 sustains 181 img/s at p95 340 ms with 0 errors, 12.6× the production peak (67,719-request stepped load test).
- The work repos are private and belong to my employer. These figures come from their benchmark reports.

</details>

### [Lannotex](https://github.com/Lourdhu02/Lannotex) · v1.0

An open-source desktop tool for labelling images, built because the existing ones slowed down on real datasets. It is offline, MIT, and on [PyPI](https://pypi.org/project/lannotex/).

- An edit on a 200-shape image takes **0.2 ms**; it used to take seconds. CI fails the build past 16 ms.
- A **900 MP** TIFF reopens in **98 ms** using 196 MB.
- Every edit reaches a recovery draft within 250 ms, and undo survives a crash. 300+ tests.
- Exports YOLO, COCO, Pascal VOC and LabelMe. [Docs](https://lourdhu02.github.io/Lannotex/)

### [SVTRv3](https://github.com/lourdu-raju/svtrv3) · meter-reading engine

A recognizer for seven-segment displays. A digit is a set of lamps, so the main head predicts the lamps and a second head cross-checks each reading as characters. Nine views of each crop counter glare and shadow. Six sizes, 3M to 55M parameters, 2 to 8 ms per image on a GPU.

<br>

<picture><source media="(prefers-color-scheme: dark)" srcset="assets/h-building-dark.svg"><img src="assets/h-building-light.svg" alt="Two. Also building"></picture>

- **[FinSentinelAI](https://github.com/Lourdhu02/fin-sentinal.ai):** questions over invoices, payslips and bank statements, answered by a local model with page-level sources. Keyword and dense search, fused and reranked. Nothing leaves the machine.
- **[ECHOME](https://github.com/Lourdhu02/echome):** an agent with episodic, semantic and procedural memory, judged by ablation on whether the memory actually helps.
- **[Achilles](https://github.com/Lourdhu02/achilles):** the modern LLM stack rebuilt from scratch in 17 tested labs, from autograd to FlashAttention in Triton.
- **Courses I wrote:** [ML systems design](https://github.com/Lourdhu02/systems-design) · [machine learning from scratch](https://github.com/Lourdhu02/machine-learning-advanced) · [building on Claude](https://github.com/Lourdhu02/claude)
- **Paper:** [No Final Save](https://philarchive.org/rec/BANNFS), on identity and persistence in machines that never shut down.

<br>

<picture><source media="(prefers-color-scheme: dark)" srcset="assets/h-notes-dark.svg"><img src="assets/h-notes-light.svg" alt="Three. Field notes"></picture>

- **Read the decoder before you blame the model.** A release fell to 64.2% exact match. The CTC decoder didn't reset its repeat check on blank frames, so `4777.1` came out as `47.1`. One line brought it back to 84.0%, and tests now pin it.
- **Profile before you buy hardware.** At 181 img/s the GPU sat at about 45% while the host CPU ran at 85–92%.
- **Never drop data silently.** Fire-and-forget archiving lost 475 objects under burst load. An on-disk spool now retries until every write lands.

<br>

<picture><source media="(prefers-color-scheme: dark)" srcset="assets/h-path-dark.svg"><img src="assets/h-path-light.svg" alt="Four. Path"></picture>

**2026 → now** · Senior AI engineer, Sujanix<br>
**2024 → 2025** · Founder, [Spacedrift](https://spacedrift.in)<br>
**2024** · Data science intern, Brainovision

<br>

<picture><source media="(max-width: 600px)" srcset="assets/closing-narrow.svg"><img src="assets/closing.svg" width="100%" alt="Think lightly of yourself and deeply of the world. Miyamoto Musashi, Dokkōdō, 1645."></picture>
