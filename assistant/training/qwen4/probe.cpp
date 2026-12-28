// One bounded, local libllama process. No server, network, GPU copy or model writes.
#include <llama.h>
#include <ggml-backend.h>
#include <gguf.h>
#include <algorithm>
#include <cstdio>
#include <cstring>
#include <iostream>
#include <iomanip>
#include <stdexcept>
#include <string>
#include <vector>

namespace {
constexpr int width = 2048, vocab_size = 248320, limit = 192, rank = 4;

void check(bool ok, const char *why) {
    if (!ok) throw std::runtime_error(why);
}

void save(const std::string &path, const std::vector<int> &labels) {
    ggml_context *arena = ggml_init({8 * 1024 * 1024, nullptr, false});
    check(arena, "ggml_init");
    ggml_tensor *a = ggml_new_tensor_2d(arena, GGML_TYPE_F32, width, rank);
    ggml_tensor *b = ggml_new_tensor_2d(arena, GGML_TYPE_F32, rank, vocab_size);
    ggml_set_name(a, "output.weight.lora_a");
    ggml_set_name(b, "output.weight.lora_b");
    std::memset(b->data, 0, ggml_nbytes(b));
    for (int i = 0; i < rank; ++i) {
        static_cast<float *>(b->data)[labels[i] * rank + i] = 1.f;
        for (int j = 0; j < width; ++j) {
            check(bool(std::cin >> static_cast<float *>(a->data)[i * width + j]), "incomplete adapter");
        }
    }
    gguf_context *out = gguf_init_empty();
    gguf_set_val_str(out, "general.type", "adapter");
    gguf_set_val_str(out, "general.name", "Rainmapper - experimental intent routing only");
    gguf_set_val_str(out, "general.architecture", "qwen4exp");
    gguf_set_val_str(out, "adapter.type", "lora");
    gguf_set_val_f32(out, "adapter.lora.alpha", rank);
    gguf_add_tensor(out, a);
    gguf_add_tensor(out, b);
    FILE *f = std::fopen(path.c_str(), "wbx");
    check(f, "cannot create new adapter file");
    check(gguf_write_to_file_ptr(out, f, false), "write failed");
    check(std::fclose(f) == 0, "close failed");
    gguf_free(out);
    ggml_free(arena);
}
}

int main(int argc, char **argv) try {
    check(argc == 3, "usage: probe MODEL NEW_ADAPTER");
    llama_log_set([](ggml_log_level level, const char *msg, void *) {
        if (level == GGML_LOG_LEVEL_ERROR) std::cerr << msg;
    }, nullptr);
    check(ggml_backend_load("/opt/homebrew/opt/ggml/libexec/libggml-cpu-apple_m1.so"), "M1 CPU backend");
    llama_backend_init();
    auto params = llama_model_default_params();
    params.n_gpu_layers = 0;
    params.load_mode = LLAMA_LOAD_MODE_MMAP;
    params.lazy_mode = LLAMA_LAZY_MODE_ON;
    params.use_extra_bufts = false;
    llama_model *model = llama_model_load_from_file(argv[1], params);
    check(model, "model load failed");
    const llama_vocab *vocab = llama_model_get_vocab(model);
    char arch[64] = {};
    llama_model_meta_val_str(model, "general.architecture", arch, sizeof(arch));
    std::cerr << "arch " << arch << " emb " << llama_model_n_embd(model) << " out "
              << llama_model_n_embd_out(model) << " vocab " << llama_vocab_n_tokens(vocab) << std::endl;
    check(std::string(arch) == "qwen4exp" && llama_model_n_embd(model) == width &&
          llama_vocab_n_tokens(vocab) == vocab_size, "unexpected model");
    std::vector<int> labels;
    for (const char c : std::string("ABCD")) {
        llama_token id;
        check(llama_tokenize(vocab, &c, 1, &id, 1, false, false) == 1, "invalid target");
        labels.push_back(id);
    }
    auto cp = llama_context_default_params();
    cp.n_ctx = 512;
    cp.n_batch = cp.n_ubatch = limit;
    cp.n_threads = cp.n_threads_batch = 4;
    // The full HC residual is wider than the final input to output.weight.
    // Extract the latter, immediately after the final mixer.
    std::vector<float> state;
    cp.cb_eval_user_data = &state;
    cp.cb_eval = [](ggml_tensor *t, bool ask, void *user) {
        if (ask) return std::strcmp(ggml_get_name(t), "result_norm") == 0;
        if (ggml_nelements(t) != width || t->type != GGML_TYPE_F32 || !ggml_is_contiguous(t)) return false;
        auto &values = *static_cast<std::vector<float> *>(user);
        values.resize(width);
        ggml_backend_tensor_get(t, values.data(), 0, width * sizeof(float));
        return true;
    };
    cp.no_perf = true;
    auto *ctx = llama_init_from_model(model, cp);
    check(ctx, "cannot create context");
    auto *batch = llama_batch_ext_init(ctx);
    check(batch, "cannot create batch");
    std::cout << std::setprecision(9) << "ready" << std::endl;
    int n;
    bool attached = false;
    while (std::cin >> n) {
        if (n == -1 || n == -2) {
            check(!attached, "already attached");
            if (n == -1) save(argv[2], labels);
            auto *adapter = llama_adapter_lora_init(model, argv[2]);
            check(adapter, "cannot load adapter");
            float scale = 1.f;
            check(llama_set_adapters_lora(ctx, &adapter, 1, &scale) == 0, "cannot activate adapter");
            attached = true;
            std::cout << "attached" << std::endl;
            continue;
        }
        check(n > 0 && n <= limit, "invalid token count");
        llama_memory_clear(llama_get_memory(ctx), true);
        llama_batch_ext_clear(batch);
        for (int i = 0; i < n; ++i) {
            llama_token token;
            check(bool(std::cin >> token) && token >= 0 && token < vocab_size, "invalid token");
            check(llama_batch_ext_add_token(batch, 0, token) == i, "add token");
            llama_pos pos = i;
            check(llama_batch_ext_set_pos(batch, i, &pos), "position");
            check(llama_batch_ext_set_output_logits(batch, i, i == n - 1), "output");
        }
        state.clear();
        check(llama_process(ctx, LLAMA_PROCESS_TYPE_DECODE, batch) == 0, "decode failed");
        auto *scores = llama_get_logits_ith(ctx, -1);
        check(state.size() == width && scores, "no hidden state or logits");
        for (int id : labels) std::cout << scores[id] << ' ';
        for (float val : state) std::cout << val << ' ';
        std::cout << std::endl;
    }
    llama_batch_ext_free(batch);
    llama_free(ctx);
    llama_model_free(model);
    llama_backend_free();
    return 0;
} catch (const std::exception &error) {
    std::cerr << error.what() << std::endl;
    return 1;
}
