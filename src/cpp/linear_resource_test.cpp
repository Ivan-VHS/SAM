#include "linear_resource.hpp"
#include <cassert>
#include <iostream>

using namespace sam::safety;

int main() {
    auto owner = resource_owner<int>::create(41, resource_kind::memory,
        read_right | write_right | move_right | release_right);
    {
        auto shared_a = owner.borrow(borrow_mode::shared);
        auto shared_b = owner.borrow(borrow_mode::shared);
        assert(shared_a.read() == 41);
        bool denied = false;
        try { auto ignored = owner.move(); (void)ignored; }
        catch (const safety_error& error) { denied = error.code() == "borrow-conflict"; }
        assert(denied);
    }
    {
        auto exclusive = owner.borrow(borrow_mode::exclusive);
        exclusive.write(42);
    }
    assert(owner.read() == 42);
    auto moved = owner.move();
    bool stale = false;
    try { (void)owner.read(); }
    catch (const safety_error& error) { stale = error.code() == "stale-owner"; }
    assert(stale);
    assert(moved.read() == 42);
    moved.release();
    std::cout << "SAM_CPP_RESOURCE_SAFETY:PASS\n";
}
