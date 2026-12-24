#include "index_generated.h"
#include "snapshot_generated.h"
#include <algorithm>
#include <array>
#include <chrono>
#include <fstream>
#include <iostream>
#include <iterator>
#include <stdexcept>
#include <string_view>

using namespace Playground::KV;

void verify(const uint8_t* data, size_t size) {
    flatbuffers::Verifier verifier(data, size);
    if (!VerifySnapshotBuffer(verifier)) throw std::runtime_error("invalid snapshot");
}

// Match std.perf.Bencher's 5 ms target, 3 warmups and 15 timed batches.
template<class Fn>
void measure(std::string name, size_t expected, Fn run) {
    size_t iterations = 1;
    auto batch = [&] {
        auto start = std::chrono::steady_clock::now();
        size_t result = 0;
        for (size_t i = 0; i < iterations; ++i) {
            result = run();
            asm volatile("" : : "r"(result) : "memory");
        }
        auto elapsed = std::chrono::steady_clock::now() - start;
        if (result != expected) throw std::runtime_error(name);
        return std::chrono::duration_cast<std::chrono::nanoseconds>(elapsed).count();
    };
    while (batch() < 5000000) iterations *= 2;
    for (int i = 0; i < 3; ++i) batch();
    std::cout << name << ' ' << iterations;
    for (int i = 0; i < 15; ++i) std::cout << ' ' << batch();
    std::cout << '\n';
}

size_t lookup(const uint8_t* data, std::string_view key) {
    for (auto entry : *GetSnapshot(data)->entries()) {
        if (entry->key()->string_view() == key) {
            auto value = entry->value()->string_view();
            return value.size() + static_cast<uint8_t>(value.back());
        }
    }
    throw std::runtime_error("missing key");
}

int main(int argc, char** argv) {
    if (argc != 2) return 2;
    std::ifstream file(argv[1], std::ios::binary);
    std::vector<uint8_t> bytes{std::istreambuf_iterator<char>(file), {}};
    auto data = bytes.data();
    verify(data, bytes.size());
    auto input = UnPackSnapshot(data);
    if (input->entries.empty()) return 1;
    flatbuffers::FlatBufferBuilder ref;
    FinishSnapshotBuffer(ref, CreateSnapshot(ref, input.get()));
    verify(ref.GetBufferPointer(), ref.GetSize());
    if (*UnPackSnapshot(ref.GetBufferPointer()) != *input) return 1;
    std::cout << "bytes " << ref.GetSize() << '\n';

    measure("cpp.encode", ref.GetSize(), [&] {
        flatbuffers::FlatBufferBuilder builder;
        FinishSnapshotBuffer(builder, CreateSnapshot(builder, input.get()));
        return builder.GetSize();
    });
    measure("cpp.decode", input->entries.size(), [&] {
        verify(data, bytes.size());
        return UnPackSnapshot(data)->entries.size();
    });
    for (bool first : {true, false}) {
        auto& item = first ? input->entries.front() : input->entries.back();
        if (item->value.empty()) return 1;
        auto expected = item->value.size() + static_cast<uint8_t>(item->value.back());
        std::string suffix = first ? ".first" : ".last";
        measure("cpp" + suffix, expected, [&] {
            verify(data, bytes.size());
            return lookup(data, item->key);
        });
        measure("verified" + suffix, expected, [&] { return lookup(data, item->key); });
    }

    auto ordered = [&] {
        verify(data, bytes.size());
        auto rows = Index::KV::GetSnapshot(data)->entries();
        if (!std::is_sorted(rows->begin(), rows->end(), [](auto a, auto b) {
            return a->key()->string_view() < b->key()->string_view();
        })) throw std::runtime_error("unsorted");
        return rows;
    };
    auto rows = ordered();
    const auto count = input->entries.size();
    std::array<const char*, 64> keys{};
    size_t expected = 0;
    for (size_t i = 0; i < keys.size(); ++i) {
        auto& item = input->entries[((i * 37 % keys.size()) * count + count / 2) / keys.size()];
        if (item->value.empty()) return 1;
        keys[i] = item->key.c_str();
        expected += item->value.size() + static_cast<uint8_t>(item->value.back());
    }
    auto query = [&](auto entries) {
        size_t sum = 0;
        for (const char* key : keys) {
            auto row = entries->LookupByKey(key);
            if (!row) throw std::runtime_error("missing key");
            auto value = row->value()->string_view();
            sum += value.size() + static_cast<uint8_t>(value.back());
        }
        return sum;
    };
    measure("cpp.sorted.check", count, [&] { return ordered()->size(); });
    measure("cpp.sorted.batch64", expected, [&] { return query(ordered()); });
    measure("cpp.sorted.warm64", expected, [&] { return query(rows); });
}
