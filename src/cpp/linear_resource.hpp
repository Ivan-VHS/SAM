#pragma once
#include <atomic>
#include <cstdint>
#include <limits>
#include <mutex>
#include <stdexcept>
#include <string>
#include <unordered_map>
#include <utility>
#include <vector>

namespace sam::safety {

enum class resource_kind { file, memory, device, dma, library, process };
enum class borrow_mode { shared, exclusive };
enum class effect_operation {
    console_read, console_write, filesystem_read, filesystem_write,
    network_receive, network_send, process_spawn, native_invoke,
    device_read, device_write, memory_allocate, memory_release
};

enum right : std::uint32_t {
    read_right = 1u << 0,
    write_right = 1u << 1,
    move_right = 1u << 2,
    release_right = 1u << 3,
    execute_right = 1u << 4,
    manage_right = 1u << 5
};

class safety_error : public std::runtime_error {
public:
    explicit safety_error(std::string code)
        : std::runtime_error(code), code_(std::move(code)) {}
    const std::string& code() const noexcept { return code_; }
private:
    std::string code_;
};

struct control_base {
    mutable std::mutex mutex;
    std::uint64_t generation{1};
    std::uint64_t owner_id{0};
    resource_kind kind{resource_kind::memory};
    std::uint32_t rights{0};
    bool active{true};
    std::uint64_t next_lease{1};
    std::unordered_map<std::uint64_t, borrow_mode> leases;
};

template<class T>
struct control final : control_base {
    explicit control(T initial) : value(std::move(initial)) {}
    T value;
};

inline std::uint64_t next_identity() {
    static std::atomic<std::uint64_t> counter{1};
    const auto id = counter.fetch_add(1, std::memory_order_relaxed);
    if (id == 0 || id == std::numeric_limits<std::uint64_t>::max())
        throw safety_error("identity-exhausted");
    return id;
}

template<class T> class resource_owner;
template<class T> class borrow_lease;

template<class T>
class borrow_lease {
public:
    borrow_lease() = delete;
    borrow_lease(const borrow_lease&) = delete;
    borrow_lease& operator=(const borrow_lease&) = delete;

    borrow_lease(borrow_lease&& other) noexcept
        : state_(std::move(other.state_)), generation_(other.generation_),
          lease_id_(other.lease_id_), mode_(other.mode_), active_(other.active_) {
        other.active_ = false;
    }

    borrow_lease& operator=(borrow_lease&& other) noexcept {
        if (this != &other) {
            close();
            state_ = std::move(other.state_);
            generation_ = other.generation_;
            lease_id_ = other.lease_id_;
            mode_ = other.mode_;
            active_ = other.active_;
            other.active_ = false;
        }
        return *this;
    }

    ~borrow_lease() { close(); }

    T read() const {
        std::lock_guard lock(state_->mutex);
        validate_locked();
        return state_->value;
    }

    void write(T value) {
        std::lock_guard lock(state_->mutex);
        validate_locked();
        if (mode_ != borrow_mode::exclusive) throw safety_error("permission-denied");
        state_->value = std::move(value);
    }

    void close() noexcept {
        if (!active_ || !state_) return;
        std::lock_guard lock(state_->mutex);
        auto it = state_->leases.find(lease_id_);
        if (it != state_->leases.end() && state_->generation == generation_)
            state_->leases.erase(it);
        active_ = false;
    }

private:
    friend class resource_owner<T>;
    borrow_lease(std::shared_ptr<control<T>> state, std::uint64_t generation,
                 std::uint64_t lease_id, borrow_mode mode)
        : state_(std::move(state)), generation_(generation), lease_id_(lease_id),
          mode_(mode), active_(true) {}

    void validate_locked() const {
        if (!active_ || !state_ || !state_->active || state_->generation != generation_)
            throw safety_error("stale-lease");
        auto it = state_->leases.find(lease_id_);
        if (it == state_->leases.end() || it->second != mode_)
            throw safety_error("stale-lease");
    }

    std::shared_ptr<control<T>> state_;
    std::uint64_t generation_{0};
    std::uint64_t lease_id_{0};
    borrow_mode mode_{borrow_mode::shared};
    bool active_{false};
};

template<class T>
class resource_owner {
public:
    static resource_owner create(T value, resource_kind kind, std::uint32_t rights) {
        if (rights == 0) throw safety_error("invalid-rights");
        auto state = std::make_shared<control<T>>(std::move(value));
        state->kind = kind;
        state->rights = rights;
        state->owner_id = next_identity();
        return resource_owner(std::move(state), 1, state_owner_id(state));
    }

    resource_owner() = delete;
    resource_owner(const resource_owner&) = delete;
    resource_owner& operator=(const resource_owner&) = delete;

    resource_owner(resource_owner&& other) {
        std::lock_guard lock(other.state_->mutex);
        other.validate_locked(right::move_right);
        if (!other.state_->leases.empty()) throw safety_error("borrow-conflict");
        state_ = std::move(other.state_);
        generation_ = other.generation_;
        owner_id_ = next_identity();
        state_->owner_id = owner_id_;
        other.valid_ = false;
    }

    resource_owner& operator=(resource_owner&& other) {
        if (this != &other) {
            release_noexcept();
            std::scoped_lock lock(state_mutex(), other.state_mutex());
            other.validate_locked(right::move_right);
            if (!other.state_->leases.empty()) throw safety_error("borrow-conflict");
            state_ = std::move(other.state_);
            generation_ = other.generation_;
            owner_id_ = next_identity();
            state_->owner_id = owner_id_;
            valid_ = true;
            other.valid_ = false;
        }
        return *this;
    }

    ~resource_owner() { release_noexcept(); }

    T read() const {
        std::lock_guard lock(state_->mutex);
        validate_locked(right::read_right);
        for (const auto& [_, mode] : state_->leases)
            if (mode == borrow_mode::exclusive) throw safety_error("borrow-conflict");
        return state_->value;
    }

    void write(T value) {
        std::lock_guard lock(state_->mutex);
        validate_locked(right::write_right);
        if (!state_->leases.empty()) throw safety_error("borrow-conflict");
        state_->value = std::move(value);
    }

    resource_owner move() {
        std::lock_guard lock(state_->mutex);
        validate_locked(right::move_right);
        if (!state_->leases.empty()) throw safety_error("borrow-conflict");
        const auto new_id = next_identity();
        state_->owner_id = new_id;
        resource_owner result(state_, generation_, new_id);
        valid_ = false;
        return result;
    }

    borrow_lease<T> borrow(borrow_mode mode) {
        std::lock_guard lock(state_->mutex);
        validate_locked(mode == borrow_mode::shared ? right::read_right : right::write_right);
        if (mode == borrow_mode::exclusive && !state_->leases.empty())
            throw safety_error("borrow-conflict");
        if (mode == borrow_mode::shared) {
            for (const auto& [_, active] : state_->leases)
                if (active == borrow_mode::exclusive) throw safety_error("borrow-conflict");
        }
        const auto id = state_->next_lease++;
        if (id == 0) throw safety_error("identity-exhausted");
        state_->leases.emplace(id, mode);
        return borrow_lease<T>(state_, generation_, id, mode);
    }

    void release() {
        std::lock_guard lock(state_->mutex);
        validate_locked(right::release_right);
        if (!state_->leases.empty()) throw safety_error("borrow-conflict");
        state_->active = false;
        state_->owner_id = 0;
        if (state_->generation == std::numeric_limits<std::uint64_t>::max())
            throw safety_error("generation-exhausted");
        ++state_->generation;
        valid_ = false;
    }

    std::uint64_t generation() const noexcept { return generation_; }

private:
    resource_owner(std::shared_ptr<control<T>> state, std::uint64_t generation, std::uint64_t owner_id)
        : state_(std::move(state)), generation_(generation), owner_id_(owner_id), valid_(true) {}

    static std::uint64_t state_owner_id(const std::shared_ptr<control<T>>& state) {
        return state->owner_id;
    }

    std::mutex& state_mutex() { return state_->mutex; }

    void validate_locked(std::uint32_t required) const {
        if (!valid_ || !state_ || !state_->active ||
            state_->generation != generation_ || state_->owner_id != owner_id_)
            throw safety_error("stale-owner");
        if (state_->kind != state_->kind) throw safety_error("wrong-resource-kind");
        if ((state_->rights & required) != required) throw safety_error("permission-denied");
    }

    void release_noexcept() noexcept {
        if (!valid_ || !state_) return;
        try {
            std::lock_guard lock(state_->mutex);
            if (state_->generation == generation_ && state_->owner_id == owner_id_ &&
                state_->leases.empty()) {
                state_->active = false;
                state_->owner_id = 0;
                if (state_->generation != std::numeric_limits<std::uint64_t>::max())
                    ++state_->generation;
            }
        } catch (...) {}
        valid_ = false;
    }

    std::shared_ptr<control<T>> state_;
    std::uint64_t generation_{0};
    std::uint64_t owner_id_{0};
    bool valid_{false};
};

struct capability_request {
    std::string principal;
    std::string resource;
    std::string object_id;
    std::uint64_t generation;
    effect_operation operation;
    std::uint64_t range_start;
    std::uint64_t range_end;
};

class host_capability_authority {
    struct grant {
        capability_request request;
        std::uint64_t expires_at;
        std::uint64_t quota;
    };
public:
    std::uint64_t issue(capability_request request, std::uint64_t expires, std::uint64_t quota) {
        if (request.principal.empty() || request.resource.empty() || request.object_id.empty() ||
            request.generation == 0 || request.range_end <= request.range_start || expires == 0 || quota == 0)
            throw safety_error("invalid-grant");
        std::lock_guard lock(mutex_);
        const auto id = next_++;
        grants_.emplace(id, grant{std::move(request), expires, quota});
        return id;
    }

    void authorize_batch(const std::vector<std::pair<std::uint64_t, capability_request>>& requests,
                         std::uint64_t now) {
        std::lock_guard lock(mutex_);
        std::vector<grant*> selected;
        std::vector<std::uint64_t> seen;
        for (const auto& [token, request] : requests) {
            if (std::find(seen.begin(), seen.end(), token) != seen.end()) throw safety_error("duplicate-grant");
            seen.push_back(token);
            auto it = grants_.find(token);
            if (it == grants_.end()) throw safety_error("missing-grant");
            auto& g = it->second;
            if (g.expires_at <= now) throw safety_error("expired-grant");
            if (g.request.principal != request.principal || g.request.resource != request.resource)
                throw safety_error("wrong-principal");
            if (g.request.object_id != request.object_id || g.request.generation != request.generation)
                throw safety_error("wrong-object");
            if (g.request.operation != request.operation) throw safety_error("wrong-operation");
            if (request.range_start < g.request.range_start || request.range_end > g.request.range_end ||
                request.range_end <= request.range_start) throw safety_error("out-of-range");
            if (g.quota == 0) throw safety_error("quota-exceeded");
            selected.push_back(&g);
        }
        for (auto* g : selected) --g->quota;
    }
private:
    std::mutex mutex_;
    std::unordered_map<std::uint64_t, grant> grants_;
    std::uint64_t next_{1};
};

} // namespace sam::safety
