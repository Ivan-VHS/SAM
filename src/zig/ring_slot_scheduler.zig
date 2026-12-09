const std = @import("std");

pub const SlotState = enum(u8) { idle, running, passed, failed, cancelled };

pub fn RingSlotScheduler(comptime N: usize) type {
    return struct {
        const Self = @This();
        states: [N]SlotState = [_]SlotState{.idle} ** N,
        count: usize = 0,

        pub fn cancelDownstream(self: *Self, failed_idx: usize) usize {
            if (failed_idx >= self.count) return 0;
            self.states[failed_idx] = .failed;
            var cancelled: usize = 0;
            var i: usize = failed_idx + 1;
            while (i < self.count) : (i += 1) {
                self.states[i] = .cancelled;
                cancelled += 1;
            }
            return cancelled;
        }
    };
}
