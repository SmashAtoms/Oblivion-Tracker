# Local models • 0.2.0-pre

Only the approved [Qwen3 4B GGUF](https://huggingface.co/Qwen/Qwen3-4B-GGUF) Q4_K_M and [llama.cpp b13724](https://github.com/ggml-org/llama.cpp/releases/tag/b13724) Windows x64 Vulkan runtime were installed. The model card specifies Apache 2.0. llama.cpp uses the [MIT license](https://github.com/ggml-org/llama.cpp/blob/master/LICENSE). Keep license files with the local distribution.

| Candidate | License shown by publisher | Decision |
| --- | --- | --- |
| [Qwen2.5 3B Instruct GGUF](https://huggingface.co/Qwen/Qwen2.5-3B-Instruct-GGUF) | Qwen Research | Smaller alternative with different terms. No local test. |
| Qwen3 4B Q4_K_M | Apache 2.0 | Approved and tested on CPU and Vulkan. Preferred with Hybrid. |
| [Qwen2.5 7B Instruct GGUF](https://huggingface.co/Qwen/Qwen2.5-7B-Instruct-GGUF) | Apache 2.0 | More memory pressure at comparable quantization. No download or performance claim. |

The Qwen2.5 candidates would require a separate prompt adapter and testing. This installation has no subscription or network dependency. Internal generation still processes tokens.

## Installation record

* Model revision bc640142c66e1fdd12af0bd68f40445458f3869b, Qwen3-4B-Q4_K_M.gguf, 2,497,280,256 bytes, SHA-256 7485fe6f11af29433bc51cab58009521f205840f5b4ae3a32fa7f92e8534fdf5 under %LOCALAPPDATA%/OblivionAtlasSandbox/companion-v1/models.
* Checked runtime ZIP SHA-256 a8bd62269e5222ba75a9434fb13342a61cf1284d32d881d4b833e17c2deab801. Executable .local/llama-b13724/llama-completion.exe. The local vulkan-tested marker enables Auto on the tested GTX 1080 Ti. Requalify after a device or runtime change.
* Settings → Verify local models checks files and digests. The adapter caches successful checks by file size, modification time and digest. Availability means files detected. A successful generated response establishes inference. A single worker loads on demand with an offline flag and unloads on completion or Stop. GPU errors retry on CPU. Busy, missing, invalid and failed workers return Classic.
* Profiles limit threads, context, generated tokens and GPU layers. Low uses 2 / 2048 / 96 / 10, Balanced uses 3 / 4096 / 170 / 99 and High uses 4 / 8192 / 280 / 99. The smaller of the selected context and profile cap applies. These are indirect resource controls, not hard memory quotas. See [measurements](PERFORMANCE.md).

## Local replacement

After reviewing origin and license, run the local picker with the sandbox environment from [validation](VALIDATION.md) and python -m atlas.companion.models. Choose a trusted local Qwen3 chat-compatible GGUF v3 under 5 GB and a matching JSON Profile with sha256, source, license, architecture set to qwen3 and template_sha256. The picker verifies the file digest. The profile's template hash is metadata, not proof of template compatibility. The adapter supplies its own fixed non-thinking Qwen3 prompt. Use Verify local models, select the new hash and qualify before relying on it. No replacement was downloaded or tested. Move a replacement pair outside the model folder after stopping the preview to unregister it. An alternative runtime implements inference.adapter.generate and the same cancellation, streaming and error contract. The Phase 1 optional Python ranker is separate.
