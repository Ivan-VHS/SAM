const std = @import("std");

pub const SlotState = enum(u8) { idle, pending, running, passed, failed, cancelled };

pub fn RingSlotScheduler(comptime N: usize) type {
    return struct {
        const Self = @This();

        states: [N]SlotState = [_]SlotState{.idle} ** N,
        count: usize = 0,

        pub fn enqueue(self: *Self) !usize {
            if (self.count >= N) return error.QueueFull;
            const index = self.count;
            self.states[index] = .pending;
            self.count += 1;
            return index;
        }

        pub fn markRunning(self: *Self, index: usize) !void {
            if (index >= self.count) return error.InvalidSlot;
            if (self.states[index] != .pending) return error.InvalidTransition;
            self.states[index] = .running;
        }

        pub fn markPassed(self: *Self, index: usize) !void {
            if (index >= self.count) return error.InvalidSlot;
            if (self.states[index] != .running) return error.InvalidTransition;
            self.states[index] = .passed;
        }

        pub fn cancelDownstream(self: *Self, failed_idx: usize) !usize {
            if (failed_idx >= self.count) return error.InvalidSlot;
            self.states[failed_idx] = .failed;
            var cancelled: usize = 0;
            var i: usize = failed_idx + 1;
            while (i < self.count) : (i += 1) {
                if (self.states[i] == .pending or self.states[i] == .running) {
                    self.states[i] = .cancelled;
                    cancelled += 1;
                }
            }
            return cancelled;
        }
    };
}

test "queue rejects capacity overflow" {
    var scheduler = RingSlotScheduler(2){};
    _ = try scheduler.enqueue();
    _ = try scheduler.enqueue();
    try std.testing.expectError(error.QueueFull, scheduler.enqueue());
}

test "failed prefix cancels only downstream work" {
    var scheduler = RingSlotScheduler(4){};
    _ = try scheduler.enqueue();
    _ = try scheduler.enqueue();
    _ = try scheduler.enqueue();
    _ = try scheduler.enqueue();

    try scheduler.markRunning(0);
    try scheduler.markPassed(0);
    try scheduler.markRunning(1);
    const cancelled = try scheduler.cancelDownstream(1);

    try std.testing.expectEqual(@as(usize, 2), cancelled);
    try std.testing.expectEqual(SlotState.passed, scheduler.states[0]);
    try std.testing.expectEqual(SlotState.failed, scheduler.states[1]);
    try std.testing.expectEqual(SlotState.cancelled, scheduler.states[2]);
}
