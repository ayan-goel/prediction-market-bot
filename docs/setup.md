# Build and run

## Build and test

Use Linux or macOS with a C++20 compiler, CMake 3.22+, nlohmann-json 3.10+, zlib, OpenSSL 3 and **libcurl 8.16+ built with WSS**. Check for WSS with `curl-config --protocols`. The Ubuntu 24.04 system curl is too old. This builds an isolated copy using OpenSSL on Ubuntu.

```bash
sudo apt-get install build-essential cmake ninja-build nlohmann-json3-dev zlib1g-dev libssl-dev curl xz-utils
mkdir -p build/deps
curl -fsSL https://curl.se/download/curl-8.24.0.tar.xz -o build/deps/curl.tar.xz
echo 'fc2186817a3966cc99567da5d7284bcd5ed0538d654a634f666ebeeeebe4b174  build/deps/curl.tar.xz' | sha256sum -c -
tar -xf build/deps/curl.tar.xz -C build/deps
cmake -S build/deps/curl-8.24.0 -B build/deps/lib -G Ninja \
  -DCMAKE_INSTALL_PREFIX="$PWD/build/deps/prefix" -DCMAKE_BUILD_TYPE=Release \
  -DBUILD_TESTING=OFF -DBUILD_CURL_EXE=OFF -DCURL_USE_LIBPSL=OFF -DCURL_USE_OPENSSL=ON
cmake --build build/deps/lib --target install -j4
cmake -S . -B build -G Ninja -DCMAKE_BUILD_TYPE=Release -DCMAKE_PREFIX_PATH="$PWD/build/deps/prefix"
cmake --build build -j4
ctest --test-dir build --output-on-failure
```

With a suitable libcurl already installed, omit the dependency build and prefix. For offline analysis only, pass `-DBUILD_RECORDER=OFF` to skip curl entirely. Tests run offline. The signing test generates temporary keys in memory.

## Run the daily pilot

Use [uv](https://docs.astral.sh/uv/) with Python 3.11+. The commands below run from the repository root. Use a fresh capture folder for each session. Keep the same manifest for comparisons during the day and start a new manifest for a new trading day.

```bash
uv sync --project research --frozen
SPLIT="$PWD/build/split" THIN="$PWD/build/thin" SIMULATE="$PWD/build/simulate" uv run --project research --frozen pytest -q research
mkdir -p captures
uv run --project research --frozen research/universe.py captures/day.jsonl
```

Use a secret manager to set `KALSHI_API_KEY_ID` and `KALSHI_PRIVATE_KEY` (unencrypted PEM) in the recorder environment. Use a read-only key. Do not pass credentials on the command line or commit them. [Kalshi authentication](https://docs.kalshi.com/getting_started/api_keys) signs only the fixed WebSocket GET handshake. Ed25519 signs the message directly and RSA uses PSS with SHA-256. The private key stays local. The client sends only fixed market subscriptions and heartbeat messages. A signature cannot select a different API path. The discovery subprocess and offline sweep deliberately drop Kalshi environment variables.

```bash
umask 077
ulimit -c 0
research/.venv/bin/python research/session.py "$PWD/build/record" captures/day.jsonl captures/run 21600
```

The wrapper checks public settlement results for held positions and periodically appends new listings. Use `--fixed` to skip listing refreshes. Running the native binary alone requires an external writer for `verified.tsv`. Run `build/record captures/day.jsonl captures/run 21600` directly for a static universe. The recorder accepts 1–86,400 seconds. Startup and subscription time count toward the window. Broad captures can require many gigabytes. Check free space before starting. During capture, inspect `health.tsv` for coverage, reconnects, free MiB, risk reservations, marked P&L and kill state. A 15-second disk check ends capture with roughly 4 GiB left. Send SIGINT for a clean recording stop. Create an empty file named `KILL` in the run folder to stop all virtual quotes while continuing to record.
